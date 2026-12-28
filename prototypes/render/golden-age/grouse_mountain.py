"""Grouse Mountain from Brockton Point, Stanley Park, across Burrard Inlet, as a golden-age travel poster
(Canadian Pacific Vancouver posters).

Run: GA_OUT=... nice uv run --with numpy --with pillow --with skia-python python grouse_mountain.py
References: references/grouse-mountain/notes.md, ref-1/ref-2 (Vancouver Wharves: the yellow sulphur pile,
conveyor galleries and a bulk carrier under the snowy North Shore; Crown Mountain's jagged top left of Grouse's
rounded hump), ref-3/ref-4 (summer forest, houses climbing the lower slopes, the Lonsdale towers, float planes),
ref-6 (the Brockton Point lawn and its conifers), _culture/notes.md (Brockton Point lighthouse, the totem poles,
SeaBus, float planes, redcedar and Douglas-fir, bald eagle; forest green, sea grey-blue, cedar red).

Skyline drawn from the notes' bearings (Crown 8.6 deg, Grouse 17.4, Fromme 25.7; Crown and Grouse both ~7 deg up)
corrected against ref-1/ref-2: Crown is pushed back with haze so Grouse is the one focal point. Season: early
winter, the top ~400 m frosted (ref-1, ref-2) so the dome carries the poster's purest white; lit ski runs at night.
Scale: 1 m ~ 1.25 design px at the far shore (3 km): houses 8-10 px, Lonsdale towers 60-110 px.

Moving elements are grouped with ids `motion-*` (clouds, boats, plane, eagle, gondola, glints, lights, stars).
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
from poster import Svg, path, smooth_path, stars, cloud_mass, moon_path  # noqa: E402
from diamond_head import render_set, mk, mk_end, GL  # noqa: E402  (galib render_set + motion marks)

PEAK = "grouse-mountain"
SHORE = 636.0
WALL = 884.0

CROWN = [(-20, 446), (60, 432), (150, 420), (230, 408), (290, 392), (340, 376), (378, 362), (398, 346), (408, 332),
         (418, 344), (430, 340), (444, 326), (456, 318), (466, 328), (476, 322), (490, 336), (520, 352), (560, 372),
         (610, 398), (670, 430), (730, 462), (790, 492), (840, 515)]
GROUSE = [(560, 600), (640, 540), (700, 488), (760, 432), (820, 380), (876, 336), (930, 308), (972, 294),
          (1000, 290), (1034, 291), (1080, 298), (1130, 312), (1190, 334), (1250, 356), (1310, 376), (1370, 400),
          (1430, 430)]
FROMME = [(1180, 420), (1250, 372), (1310, 348), (1370, 338), (1440, 334), (1520, 338), (1580, 346), (1620, 352)]


def interp(pts, x):
    if x <= pts[0][0]:
        return pts[0][1]
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        if xa <= x <= xb:
            return ya + (yb - ya) * (x - xa) / max(1e-6, xb - xa)
    return pts[-1][1]


PAL = {
    "noon": dict(
        sky=[(0, "#3c6eb4"), (0.6, "#7aa6d4"), (1, "#d4e2e8")], cloud=("#ffffff", "#c4d0e0"),
        far="#7590ac", far_sh="#62809e", far_snow="#e4ecf4", far_snow_sh="#bccbdc",
        fro="#4e6e78", fro_sh="#425e6c", fro_snow="#dce6ee",
        gro="#2c4c48", gro_lit="#3c6458", gro_sh="#22403e", snow="#f8fafa", snow_sh="#c6d4e2", run="#eef2f2", frost="#8aa2ac",
        bench="#2a4a3e", bench2="#22402f", tree="#1a3428", house="#cfc6b0", house_sh="#aca492", roof="#5e5650",
        sulphur="#f0d860", sulphur_sh="#d4b440", steel="#6c8ca0", steel_dk="#4c6478", whf="#c8c4b8", whf_sh="#9c988c",
        tower="#d6d4cc", tower_sh="#a8a8a4", hull="#26324a", hull_red="#a83a30", deck="#f2f0e6",
        sea=[(0, "#4a6c86"), (0.4, "#3a5a78"), (1, "#28465e")], chop="#8eaac0",
        wall="#9a988e", wall_sh="#7a786e", walk="#d8d0bc", lawn="#5a8a44", lawn2="#4a7a3a",
        lh="#f6f4ee", lh_sh="#c8c8c4", lh_red="#c8392e", cedar="#2c4a2a", cedar_lit="#46683a", bark="#8a4a32",
        ink="#1c2228", gondola="#c8392e", win=None),
    "night": dict(
        sky=[(0, "#080c2a"), (0.6, "#1c2664"), (1, "#3a4686")], cloud=("#5a62a0", "#343a78"),
        far="#3e4a86", far_sh="#323c76", far_snow="#9aa2d6", far_snow_sh="#7078b0",
        fro="#2a3468", fro_sh="#222c5c", fro_snow="#8890c8",
        gro="#1e2a58", gro_lit="#283668", gro_sh="#18224c", snow="#c8ceee", snow_sh="#949cd0", run="#fff8e0", frost="#56609a",
        bench="#1a2450", bench2="#141e46", tree="#121a40", house="#2a3462", house_sh="#202a56", roof="#161e44",
        sulphur="#d8a850", sulphur_sh="#9a7440", steel="#36407a", steel_dk="#262e60", whf="#2e386a", whf_sh="#222a5a",
        tower="#2a3466", tower_sh="#1e2858", hull="#121838", hull_red="#3a2240", deck="#3a4274",
        sea=[(0, "#26306a"), (0.4, "#1e2a60"), (1, "#182456")], chop="#5462a0",
        wall="#4a4e80", wall_sh="#383c6e", walk="#6a6ea0", lawn="#26345a", lawn2="#1e2c50",
        lh="#8a90c4", lh_sh="#5a609a", lh_red="#4a2c50", cedar="#101632", cedar_lit="#1e2850", bark="#2a1c34",
        ink="#0a0c22", gondola="#ffcf6a", win="#ffcf6a"),
    "dusk": dict(
        sky=[(0, "#33408c"), (0.5, "#8a78b4"), (0.85, "#eaa49a"), (1, "#f6cc9c")], cloud=("#ffd8c4", "#b888a8"),
        far="#9a8cb4", far_sh="#7e74a0", far_snow="#f6d0d0", far_snow_sh="#c0a4c0",
        fro="#5a5a80", fro_sh="#4c4c72", fro_snow="#ecc4c8",
        gro="#363e5a", gro_lit="#4a4e6a", gro_sh="#2c3450", snow="#ffe4dc", snow_sh="#d4a8bc", run="#fff0e8", frost="#8a84a4",
        bench="#303a4e", bench2="#283246", tree="#1e2634", house="#e8c8b0", house_sh="#b89c98", roof="#5a4650",
        sulphur="#f4cc70", sulphur_sh="#d0a050", steel="#7a7c9c", steel_dk="#5a5c7c", whf="#d8b8a8", whf_sh="#a88c90",
        tower="#e8c8b8", tower_sh="#b49ca4", hull="#2c2a44", hull_red="#9a4038", deck="#f4dccc",
        sea=[(0, "#6a6a9a"), (0.4, "#4e5484"), (1, "#343c66")], chop="#b4a4c0",
        wall="#9a8c90", wall_sh="#7a6c78", walk="#dcc4b4", lawn="#5a6a44", lawn2="#4a5a3c",
        lh="#fbe8dc", lh_sh="#cfb4b4", lh_red="#c8463a", cedar="#2a3028", cedar_lit="#4a4a38", bark="#7a4434",
        ink="#1e1c28", gondola="#d8463a", win="#ffd27a"),
}


def conifer(s, x, yb, h, col, lit=None, w=None):
    """A Pacific conifer as a narrow spire with a drooping leader (hemlock / fir at distance)."""
    w = w or h * 0.32
    s.p(path([(x - w / 2, yb), (x - w * 0.12, yb - h * 0.55), (x - w * 0.28, yb - h * 0.5), (x, yb - h),
              (x + w * 0.28, yb - h * 0.5), (x + w * 0.12, yb - h * 0.55), (x + w / 2, yb)]), col)
    if lit:
        s.p(path([(x, yb - h), (x + w * 0.28, yb - h * 0.5), (x + w * 0.12, yb - h * 0.55), (x + w / 2, yb), (x + w * 0.1, yb)]), lit)


def build(mode, W, H):
    c = PAL[mode]
    night = mode == "night"
    s = Svg(W, H)
    s.rect(0, 0, W, SHORE + 2, s.vgrad(c["sky"], 0, SHORE))
    if night:
        moon = (1300, 140)
        mk(s, "stars", "stars")
        stars(s, random.Random(17), 280, 380, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 80 or GL.in_title(x, y))
        mk_end(s, "stars")
        s.circle(*moon, 120, s.rgrad([(0, "#c9c3ef", 0.35), (1, "#c9c3ef", 0)], *moon, 120))
        s.circle(*moon, 38, "#fbf3d6")
    mk(s, "clouds", "clouds")
    cloud_mass(s, 1360, 262, 300, 64, 4, c["cloud"][0], c["cloud"][1], light=1)
    mk_end(s, "clouds")

    # ---------------- Crown Mountain and the Capilano side: far, hazy, a jagged snowy top (the Camel at its left)
    s.p(path(CROWN + [(860, SHORE), (-20, SHORE)]), c["far"])
    cr = s.clip(path(CROWN + [(860, SHORE), (-20, SHORE)]))
    s.add(f'<g clip-path="url(#{cr})">')
    snow_top = [(x, y - 4) for x, y in CROWN if 300 <= x <= 620]
    g = random.Random(3)
    snow_bot = [(x, y + 14 + 16 * math.exp(-((x - 450) / 80.0) ** 2) + g.uniform(-3, 3)) for x, y in snow_top[::-1]]
    s.p(path(snow_top + snow_bot), c["far_snow"])
    # rock of the Camel and Crown's summit block, shaded faces turned west (light from the south-west, right)
    s.p(path([(408, 332), (400, 350), (386, 372), (398, 372), (412, 352), (418, 344)]), c["far_sh"])
    s.p(path([(456, 318), (448, 340), (436, 366), (452, 366), (462, 340), (466, 328)]), c["far_sh"])
    # (the flank shade planes were dropped: on a far hazy ridge they read as ski-run stripes)
    s.add("</g>")

    # ---------------- Mount Fromme (right, a broad flat-topped forest ridge, mid haze)
    fro = FROMME + [(1620, SHORE), (1180, SHORE)]
    s.p(path(fro), c["fro"])
    fc = s.clip(path(fro))
    s.add(f'<g clip-path="url(#{fc})">')
    s.p(smooth_path([(x, y - 3) for x, y in FROMME[1:]] + [(x, y + 18 + 8 * math.sin(x / 37.0)) for x, y in FROMME[1:][::-1]]),
        c["fro_snow"])
    for x in [1290, 1380, 1470, 1550]:
        s.p(path([(x, interp(FROMME, x) + 10), (x + 10, interp(FROMME, x) + 10), (x - 30, SHORE), (x - 70, SHORE)]), c["fro_sh"])
    s.add("</g>")

    # ---------------- Grouse: the rounded hump, frosted forest on top, ski runs, gondola, the turbine
    gro = GROUSE + [(1450, SHORE), (540, SHORE)]
    s.p(path(gro), c["gro"])
    gc = s.clip(path(gro))
    s.add(f'<g clip-path="url(#{gc})">')
    # broad lit face to the right of the summit fall line, spur shadows to the left (light from the right)
    s.p(smooth_path([(1000, 292), (1120, 310), (1260, 360), (1420, 440), (1440, SHORE), (1060, SHORE), (1010, 470)]), c["gro_lit"])
    for (xt, xb_, w) in [(840, 700, 60), (930, 840, 46), (1160, 1110, 50)]:
        s.p(smooth_path([(xt, interp(GROUSE, xt) + 30), (xt + 14, interp(GROUSE, xt) + 40), (xb_ + w * 0.4, SHORE),
                         (xb_ - w * 0.6, SHORE)]), c["gro_sh"])
    # the frosted top: rime and snow on the trees over the top ~300 m -- a pale cap whose lower edge breaks into
    # stands of frosted firs (rows of small spires, thinning downward), not a white blanket
    sr = random.Random(11)
    capt = [(x, interp(GROUSE, x) - 4) for x in range(640, 1441, 8)]
    capd = {}
    capb = []
    for x, y in capt[::-1]:
        d = 62 * math.exp(-((x - 1000) / 260.0) ** 2) + 16 + 5 * math.sin(x / 29.0) + sr.uniform(-2, 2)
        capd[x] = d
        capb.append((x, y + 4 + d))
    s.p(path(capt + capb), c["snow"])
    # shade on the cap left of the summit (the spur faces turned away from the sun)
    s.p(path([(1000, 290), (960, 298), (900, 324), (840, 360), (780, 404), (740, 440), (700, 470), (760, 470),
              (830, 410), (900, 370), (960, 336), (990, 310)]), c["snow_sh"])
    # frosted firs: the cap's lower half is a band of frosted spires (one ragged edge of tips), and under the cap
    # edge the forest's own spire tips stand rimed (a second ragged band in the shade snow ink)
    def tips(xs, ybase, hmin, hmax, width=(8, 13)):
        # galib.stand_edge: spires in groups with bare gaps, every tree its own height (never a regular zigzag)
        return GL.stand_edge(xs[0], xs[-1], ybase, sr.randrange(10 ** 6), height=(hmin, hmax), width=width,
                             group=(2, 6), gap=(4, 26))
    xs = list(range(644, 1436, 14))
    capy = dict(capt)
    rim = tips(xs, lambda x: capy.get(x - x % 8, interp(GROUSE, x)) + 4 + capd.get(x - x % 8, 30) + 14, 10, 18)
    _ = rim  # (the rimed second band was dropped: its tips interlocked with the forest tips into sub-grain slivers)
    ft = tips(xs, lambda x: capy.get(x - x % 8, interp(GROUSE, x)) + 4 + capd.get(x - x % 8, 30) + 30, 10, 18)
    s.p(path(ft + [(1436, SHORE), (644, SHORE)]), c["gro"])
    band = tips(xs, lambda x: capy.get(x - x % 8, interp(GROUSE, x)) + 4 + capd.get(x - x % 8, 30), 12, 20, width=(13, 20))
    s.p(path(band + [(x, capy.get(x - x % 8, interp(GROUSE, x)) + 4 + capd.get(x - x % 8, 30) + 2) for x in xs[::-1]]),
        c["frost"])
    # the lit face and spur shadows again over the forest below the cap, their tops on the same spire tips
    lt_ = [(x, y) for x, y in ft if x >= 1044]
    s.p(path(lt_ + [(1440, SHORE), (1044, SHORE)]), c["gro_lit"])
    for (xt, xb_, w) in [(820, 700, 60), (920, 840, 46), (1170, 1110, 50)]:
        yt = max([y for x, y in ft if abs(x - xt) < 16] or [interp(GROUSE, xt) + 100]) + 6
        s.p(smooth_path([(xt, yt), (xt + 14, yt + 6), (xb_ + w * 0.4, SHORE), (xb_ - w * 0.6, SHORE)]), c["gro_sh"])
    # ski runs: three long straight-sided cuts from the cap down through the forest, square feet
    for (xt, xb_, yb_, w) in [(975, 930, 486, 11), (1030, 1040, 500, 9), (1090, 1130, 470, 8)]:
        yt = interp(GROUSE, xt) + 20
        s.p(path([(xt - w * 0.5, yt), (xt + w * 0.5, yt), (xb_ + w * 0.6, yb_), (xb_ - w * 0.6, yb_)]), c["run"])
        if night:
            # lit for night skiing: the run itself glows warm white, with lamp dots along its edge
            for t in (0.15, 0.4, 0.65, 0.9):
                s.circle(xt + (xb_ - xt) * t - w * 0.7, yt + (yb_ - yt) * t, 2.2, "#ffe7a0")
    s.add("</g>")
    # Eye of the Wind on the summit (65 m at 9.9 km ~ 19 px) and the Skyride
    tx, ty = 1012, interp(GROUSE, 1012)
    s.p(path([(tx - 1.6, ty + 2), (tx + 1.6, ty + 2), (tx + 0.9, ty - 18), (tx - 0.9, ty - 18)]), "#f4f4f0" if not night else "#c8ccf0")
    for a in (90, 210, 330):
        r_ = math.radians(a)
        s.p(path([(tx, ty - 18), (tx + 10 * math.cos(r_) + 1, ty - 18 - 10 * math.sin(r_)), (tx + 10 * math.cos(r_) - 1, ty - 18 - 10 * math.sin(r_))]),
            "#f4f4f0" if not night else "#c8ccf0")
    if night:
        s.circle(tx, ty - 18, 3, "#ff6a5a")
    mk(s, "gondola", "trains")
    s.add(f'<path d="M905,560 L986,{interp(GROUSE, 986) + 8:.1f}" stroke="{c["ink"] if not night else "#5a6098"}" stroke-width="1.4" fill="none"/>')
    for t in (0.35, 0.7):
        gx_, gy_ = 905 + (986 - 905) * t, 560 + (interp(GROUSE, 986) + 8 - 560) * t
        s.rect(gx_ - 3.5, gy_ + 1, 7, 6, c["gondola"])
    mk_end(s, "gondola")

    # ---------------- the North Shore benches: houses among conifers on stepped tiers, thinning upward
    bench = [(x, 556 + 14 * math.sin(x / 140.0) + 8 * math.sin(x / 53.0)) for x in range(-20, 1641, 20)]
    s.p(smooth_path(bench + [(1640, SHORE), (-20, SHORE)]), c["bench"])
    hr = random.Random(21)

    def tree_line(x0, x1, yfun, hmin, hmax, ink):
        """Trees behind a tier as ONE ragged band of spires in groups with gaps (galib.stand_edge)."""
        pts = GL.stand_edge(x0, x1, yfun, hr.randrange(10 ** 6), height=(hmin, hmax), width=(11, 16), group=(2, 6),
                            gap=(6, 30))
        pts += [(pts[-1][0], yfun(pts[-1][0]) + 14), (x0, yfun(x0) + 14)]
        s.p(path(pts), ink)

    for tier, (y0, dens) in enumerate([(578, 0.45), (606, 0.7)]):
        def yb_of(xx, y0=y0):
            return y0 + 3 * math.sin(xx / 61.0) + interp(bench, xx) - 556
        x = -10.0
        while x < 1610:
            run = hr.uniform(60, 160)
            # trees behind each tier first: a ragged band of spires along the tier, darker than the bench
            tree_line(x - 10, x + run + 10, lambda xx: yb_of(xx) - 4, 8, 16, c["tree"])
            if hr.random() < dens and not (230 < x < 430 and tier > 1):
                # houses in clusters of 2-5 that touch (one facade shape per cluster), gabled roofs, gaps between
                xx = x + hr.uniform(0, 20)
                while xx < x + run - 12:
                    n = hr.randint(2, 5)
                    hc = hr.uniform(6, 8)  # one wall height per cluster: a calm sloped eave line, no sliver steps
                    hs = []
                    for j in range(n):
                        w, h = hr.uniform(8, 11), hc + 0 * hr.uniform(6, 8)
                        hs.append((xx, w, h, yb_of(xx)))
                        xx += w
                    # one facade polygon and one roof polygon per cluster (no seams between touching houses)
                    top = []
                    for (hx_, w, h, yb) in hs:
                        top += [(hx_, yb - h), (hx_ + w, yb - h)]
                    x_end = hs[-1][0] + hs[-1][1]
                    s.p(path(top + [(x_end, hs[-1][3] + 2), (hs[0][0], hs[0][3] + 2)]), c["house"])
                    roof = []
                    for (hx_, w, h, yb) in hs:
                        roof += [(hx_ - (1.5 if hx_ == hs[0][0] else 0), yb - h), (hx_ + w / 2, yb - h - 4.5)]
                    roof.append((x_end + 1.5, hs[-1][3] - hs[-1][2]))
                    roof += [(hx_ + w, yb - h + 1.5) for (hx_, w, h, yb) in hs[::-1]][:1] + \
                            [(hx_, yb - h + 1.5) for (hx_, w, h, yb) in hs[::-1]]
                    s.p(path(roof), c["roof"])
                    if night:
                        for (hx_, w, h, yb) in hs:
                            if hr.random() < 0.7:
                                s.rect(hx_ + 2.5, yb - h + 2.5, 3.2, 2.6, c["win"])
                    xx += hr.uniform(16, 40)
            x += run + hr.uniform(10, 50)

    # ---------------- the waterfront: Vancouver Wharves (left), St Paul's, warehouses, the Lonsdale towers (right)
    s.rect(-10, SHORE - 14, W + 20, 16, c["whf_sh"])
    # sulphur pile and conveyor galleries on trestles (ref-1)
    s.p(smooth_path([(250, SHORE - 6), (300, SHORE - 34), (330, SHORE - 50), (360, SHORE - 50), (392, SHORE - 30), (440, SHORE - 6)]), c["sulphur"])
    s.p(path([(345, SHORE - 50), (360, SHORE - 50), (392, SHORE - 30), (440, SHORE - 6), (380, SHORE - 6)]), c["sulphur_sh"])
    for (xa, ya, xb, yb) in [(120, SHORE - 30, 330, SHORE - 64), (330, SHORE - 64, 470, SHORE - 64), (200, SHORE - 44, 280, SHORE - 74)]:
        s.p(path([(xa, ya), (xb, yb), (xb, yb + 4), (xa, ya + 4)]), c["steel"])
    for x in (150, 220, 330, 400, 470):
        s.rect(x - 1.5, SHORE - 64 + (330 - min(x, 330)) * 0.15, 3, 60, c["steel_dk"])
    s.rect(458, SHORE - 80, 14, 76, c["steel_dk"])  # loading tower
    # warehouses and sheds: long low flat facades in two tones
    wr = random.Random(8)
    x = 480.0
    while x < 1320:
        w, h = wr.uniform(30, 70), wr.uniform(9, 16)
        s.rect(x, SHORE - 6 - h, w * 0.78, h, c["whf"])
        s.rect(x + w * 0.78, SHORE - 6 - h, w * 0.22, h, c["whf_sh"])
        if night and wr.random() < 0.6:
            s.rect(x + 4, SHORE - 6 - h * 0.6, w * 0.4, 2.4, c["win"])
        x += w + wr.uniform(6, 30)
    # St Paul's church (Ustlawn): white facade, two spires
    chx = 690
    s.rect(chx, SHORE - 30, 34, 24, "#f4f2ea" if not night else "#2a3060")
    for sx_ in (chx + 2, chx + 26):
        s.rect(sx_, SHORE - 46, 6, 40, "#f4f2ea" if not night else "#2a3060")
        s.p(path([(sx_ - 1, SHORE - 46), (sx_ + 3, SHORE - 62), (sx_ + 7, SHORE - 46)]), c["roof"])
    s.p(path([(chx, SHORE - 30), (chx + 17, SHORE - 40), (chx + 34, SHORE - 30)]), c["roof"])
    # the Lonsdale towers at the right edge (40-95 m: 50-110 px), in front of the benches' houses
    tr = random.Random(5)
    for (x, w, h) in [(1312, 24, 70), (1340, 30, 104), (1376, 22, 82), (1402, 28, 92), (1436, 22, 60), (1462, 30, 76)]:
        s.rect(x, SHORE - 8 - h, w * 0.3, h, c["tower_sh"])
        s.rect(x + w * 0.3, SHORE - 8 - h, w * 0.7, h, c["tower"])
        s.rect(x - 1, SHORE - 10 - h, w + 2, 3, c["tower"])
        for yy in range(int(SHORE - 8 - h + 5), int(SHORE - 12), 6):
            if night:
                if tr.random() < 0.7:
                    s.rect(x + w * 0.35, yy, w * 0.58, 2.2, c["win"], f'fill-opacity="{tr.uniform(0.7, 1):.2f}"')
            else:
                pass  # flat facades by day; lit window rows at night only
    if night:
        # floodlit terminal: an amber glow over the wharves
        s.circle(330, SHORE - 30, 140, s.rgrad([(0, "#ffb060", 0.45), (1, "#ffb060", 0)], 330, SHORE - 30, 140))
        lr = random.Random(9)
        for k in range(26):
            s.circle(lr.uniform(110, 480), SHORE - lr.uniform(10, 80), 1.6, "#ffd890")

    # ---------------- Burrard Inlet
    s.rect(0, SHORE, W, H - SHORE, s.vgrad(c["sea"], SHORE, WALL))
    cr_ = random.Random(31)
    for i in range(10):
        y = SHORE + 10 + (i ** 1.35) * 14
        if y > WALL - 8:
            break
        x0 = cr_.uniform(-40, 1560)
        w = cr_.uniform(40, 170) * (1 + i / 14)
        s.rect(x0, y, w, 2.6 + i * 0.16, c["chop"], 'fill-opacity="0.3"')
    # bulk carrier loading at the wharves (200 m ~ 250 px), hull dark over red boot-top
    mk(s, "boats", "boats")
    s.p(path([(-30, SHORE - 18), (250, SHORE - 18), (262, SHORE - 8), (250, SHORE + 6), (-30, SHORE + 6)]), c["hull"])
    s.rect(-30, SHORE + 1, 286, 5, c["hull_red"])
    s.rect(180, SHORE - 44, 40, 26, c["deck"])
    s.rect(194, SHORE - 56, 8, 12, c["hull_red"])
    for x in (30, 80, 130):
        s.p(path([(x, SHORE - 18), (x + 4, SHORE - 18), (x + 20, SHORE - 48), (x + 16, SHORE - 48)]), c["steel_dk"])
    # SeaBus crossing (34 m at ~1 km: 70 px): the low white double-ended ferry
    sbx, sby = 1120, 678
    s.p(smooth_path([(sbx - 40, sby), (sbx + 40, sby), (sbx + 36, sby + 8), (sbx - 36, sby + 8)]), c["deck"] if not night else "#3a4070")
    s.rect(sbx - 30, sby - 9, 60, 9, c["deck"] if not night else "#2a3060")
    s.rect(sbx - 30, sby - 6, 60, 3, "#2a3a58" if not night else c["win"])
    s.p(smooth_path([(sbx - 52, sby + 8), (sbx + 50, sby + 9), (sbx, sby + 12)]), c["chop"], 'fill-opacity="0.6"')
    # sailboat nearer (mast 15 m at ~350 m: ~120 px)
    bx, by = 470, 780
    s.p(smooth_path([(bx - 40, by), (bx + 46, by - 2), (bx + 36, by + 12), (bx - 32, by + 12)]), c["deck"] if not night else "#2a3060")
    s.rect(bx - 1, by - 122, 2.4, 122, c["ink"])
    s.p(path([(bx + 2, by - 118), (bx + 50, by - 8), (bx + 2, by - 8)]), c["deck"] if not night else "#3a4070")
    s.p(path([(bx - 2, by - 110), (bx - 36, by - 10), (bx - 2, by - 10)]), "#c8392e" if not night else "#2a2a54")
    if night:
        s.circle(bx, by - 122, 2.2, "#ff6a5a")
    mk_end(s, "boats")
    if not night:
        # a Harbour Air Beaver taking off toward Coal Harbour, spray at its floats
        mk(s, "plane", "boats")
        px_, py_ = 860, 706
        s.p(smooth_path([(px_ - 44, py_ - 14), (px_ + 30, py_ - 16), (px_ + 42, py_ - 12), (px_ + 30, py_ - 6), (px_ - 40, py_ - 8)]), "#f4f2ea")
        s.rect(px_ - 50, py_ - 26, 100, 5, "#2a5a8a")
        s.p(path([(px_ - 44, py_ - 14), (px_ - 52, py_ - 30), (px_ - 44, py_ - 30), (px_ - 34, py_ - 14)]), "#2a5a8a")
        s.rect(px_ - 30, py_ - 16, 50, 3, "#e8b832")
        for dx in (-20, 20):
            s.rect(px_ + dx - 1, py_ - 8, 2, 6, c["ink"])
        s.p(smooth_path([(px_ - 40, py_ - 2), (px_ + 36, py_ - 2), (px_ + 30, py_ + 2), (px_ - 34, py_ + 2)]), c["ink"])
        s.p(smooth_path([(px_ - 90, py_ + 2), (px_ - 30, py_ - 4), (px_ + 40, py_ + 2), (px_ - 20, py_ + 6)]), "#ffffff", 'fill-opacity="0.8"')
        mk_end(s, "plane")
    else:
        mk(s, "glints", "glints")
        moon_path(s, 1300, SHORE + 6, WALL - 6, 22, 130, "#f3e3ae", 0.6, random.Random(93))
        gl = random.Random(4)
        for k in range(90):  # shore lights trembling on the inlet
            x = gl.uniform(0, 1500)
            y = SHORE + 4 + gl.random() ** 1.8 * 110
            col = "#ffb060" if x < 480 else c["win"]
            s.rect(x, y, gl.uniform(3, 9), 1.8, col, f'fill-opacity="{0.6 - 0.4 * (y - SHORE) / 120:.2f}"')
        mk_end(s, "glints")

    # a bald eagle soaring and gulls (day)
    if not night:
        mk(s, "eagle", "birds")
        ex, ey = 1160, 170
        s.p(f"M{ex - 46},{ey + 6} Q{ex - 22},{ey - 10} {ex},{ey} Q{ex + 22},{ey - 10} {ex + 46},{ey + 6} "
            f"Q{ex + 22},{ey - 2} {ex},{ey + 6} Q{ex - 22},{ey - 2} {ex - 46},{ey + 6} Z", "#2a221c")
        s.circle(ex, ey - 1, 4, "#f4f2ea")
        s.p(path([(ex - 5, ey + 5), (ex + 5, ey + 5), (ex, ey + 14)]), "#f4f2ea")
        for (gx, gy, k) in [(600, 760, 1.0), (640, 740, 0.8), (1000, 800, 1.2)]:
            s.add(f'<path d="M{gx - 9 * k},{gy} Q{gx - 4 * k},{gy - 5 * k} {gx},{gy} Q{gx + 4 * k},{gy - 5 * k} {gx + 9 * k},{gy}" '
                  f'stroke="#f4f4f0" stroke-width="{2.2 * k:.1f}" fill="none" stroke-linecap="round"/>')
        mk_end(s, "eagle")

    # ---------------- the seawall (granite blocks), the path and the Brockton Point lawn
    s.rect(0, WALL, W, 26, c["wall"])
    s.rect(0, WALL, W, 4, c["wall_sh"])
    br = random.Random(2)
    x = 0
    while x < W:
        x += br.uniform(60, 110)
        s.rect(x, WALL + 6, 2.4, 20, c["wall_sh"])
    s.rect(0, WALL + 26, W, 22, c["walk"])
    s.p(smooth_path([(-10, WALL + 48), (600, WALL + 50), (1200, WALL + 46), (1610, WALL + 50)], close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["lawn"])
    s.p(smooth_path([(-10, 990), (800, 1000), (1610, 984)], close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["lawn2"])
    # cyclists and walkers on the seawall path
    if not night:
        for (x, col) in []:  # (cyclists dropped: sub-grain wheels in the calm foot)
            yb = WALL + 42
            s.circle(x - 9, yb - 4, 5, "none", f'stroke="{c["ink"]}" stroke-width="1.6"')
            s.circle(x + 9, yb - 4, 5, "none", f'stroke="{c["ink"]}" stroke-width="1.6"')
            s.p(path([(x - 4, yb - 6), (x + 4, yb - 6), (x + 2, yb - 22), (x - 2, yb - 22)]), col)
            s.circle(x, yb - 26, 3.5, "#8a5a3a")

    # Canada geese grazing on the lawn and a park bench (day); the lawn stays calm along the foot
    if not night:
        gg = random.Random(6)
        for (x, y, k) in [(44, 972, 1.5), (92, 982, 1.6), (150, 968, 1.4)]:
            fl = 1 if gg.random() < 0.5 else -1
            s.p(smooth_path([(x - 12 * k, y), (x - 4 * k, y - 7 * k), (x + 10 * k, y - 6 * k), (x + 14 * k, y - 1), (x, y + 3 * k)]), "#7a6a58")
            s.p(smooth_path([(x - 6 * k, y - 3 * k), (x + 6 * k, y - 5 * k), (x + 12 * k, y - 1), (x, y + 1)]), "#5a4c40")
            hx = x - fl * 12 * k
            s.p(path([(hx - 1.6 * k, y - 4 * k), (hx + 1.6 * k, y - 4 * k), (hx + fl * -2 * k + 1.6 * k, y - 18 * k), (hx + fl * -2 * k - 1.6 * k, y - 18 * k)]), "#1c1c22")
            s.circle(hx - fl * 2 * k, y - 19 * k, 3 * k, "#1c1c22")
            s.rect(hx - fl * 2 * k - 2 * k, y - 19 * k, 4 * k, 2 * k, "#f4f2ea")
            pass  # (legs dropped: sub-grain)
        # (the park bench was dropped: it broke the calm foot band under the app's plan line)

    # Brockton Point lighthouse (10.5 m): a square white tower on an arch over the path, red lantern
    lx, ly = 250, WALL + 26
    s.rect(lx - 26, ly - 70, 52, 70, c["lh"])
    s.rect(lx - 26, ly - 70, 14, 70, c["lh_sh"])
    s.p(f"M{lx - 14},{ly} L{lx - 14},{ly - 30} Q{lx},{ly - 46} {lx + 14},{ly - 30} L{lx + 14},{ly} Z", c["ink"] if not night else "#0a0c20")
    s.rect(lx - 18, ly - 150, 36, 80, c["lh"])
    s.rect(lx - 18, ly - 150, 10, 80, c["lh_sh"])
    s.rect(lx - 24, ly - 156, 48, 6, c["lh_red"])
    s.rect(lx - 10, ly - 178, 20, 22, c["lh_red"])
    s.rect(lx - 6, ly - 174, 12, 10, "#f4f0e0" if not night else "#2a2c58")
    s.p(path([(lx - 12, ly - 178), (lx, ly - 190), (lx + 12, ly - 178)]), c["lh_red"])

    # the totem poles on the lawn: carved red cedar, black/red/turquoise formline, thunderbird wings on top
    for (x, h, w, seed) in [(1150, 310, 36, 1), (1250, 260, 30, 2)]:
        yb = 1000
        tr2 = random.Random(seed)
        s.rect(x - w / 2, yb - h, w, h, c["bark"] if not night else "#1a1430")
        seg = h / 4.4
        wood = c["bark"] if not night else "#1a1430"
        blk = "#1c1c22" if not night else "#06081a"
        red = "#c8392e" if not night else "#2a1a38"
        teal = "#2a8a8a" if not night else "#16244a"
        eye_w = "#f4f0e0" if not night else "#3a3c6c"
        for k in range(4):
            y0 = yb - h + 18 + k * seg
            kind = (k + seed) % 3
            # brows: black U-forms; eyes: black ovoids with a pale inner ovoid; then a beak, a nose or a mouth
            for ex_ in (-1, 1):
                ex = x + ex_ * w * 0.24
                s.p(f"M{ex - w * 0.22:.1f},{y0 + seg * 0.2:.1f} Q{ex:.1f},{y0 + seg * 0.04:.1f} {ex + w * 0.22:.1f},{y0 + seg * 0.2:.1f} "
                    f"L{ex + w * 0.22:.1f},{y0 + seg * 0.26:.1f} Q{ex:.1f},{y0 + seg * 0.12:.1f} {ex - w * 0.22:.1f},{y0 + seg * 0.26:.1f} Z", blk)
                s.p(f"M{ex - w * 0.2:.1f},{y0 + seg * 0.36:.1f} Q{ex:.1f},{y0 + seg * 0.24:.1f} {ex + w * 0.2:.1f},{y0 + seg * 0.36:.1f} "
                    f"Q{ex:.1f},{y0 + seg * 0.48:.1f} {ex - w * 0.2:.1f},{y0 + seg * 0.36:.1f} Z", blk)
                pass  # (white eye dots dropped: sub-grain specks)
            if kind == 0:   # raven / eagle: a beak
                s.p(path([(x - w * 0.14, y0 + seg * 0.45), (x + w * 0.14, y0 + seg * 0.45), (x + w * 0.05, y0 + seg * 0.82), (x - w * 0.05, y0 + seg * 0.82)]), red)
            elif kind == 1:  # bear: a broad nose and a mouth of teeth
                s.rect(x - w * 0.16, y0 + seg * 0.46, w * 0.32, seg * 0.12, teal)
                s.rect(x - w * 0.36, y0 + seg * 0.66, w * 0.72, seg * 0.14, blk)
                pass  # (teeth strip dropped: sub-grain)
            else:           # human / frog: a red mouth
                s.rect(x - w * 0.3, y0 + seg * 0.66, w * 0.6, seg * 0.1, red)
            # the figure's arms/paws on its sides, painted teal
            s.rect(x - w / 2, y0 + seg * 0.82, w * 0.22, seg * 0.12, teal)
            s.rect(x + w / 2 - w * 0.22, y0 + seg * 0.82, w * 0.22, seg * 0.12, teal)
        _ = wood
        wing = "#1c1c22" if not night else "#0c0c20"
        s.p(path([(x - w / 2, yb - h + 10), (x - w * 2.2, yb - h - 4), (x - w * 2.0, yb - h + 8), (x - w / 2, yb - h + 22)]), wing)
        s.p(path([(x + w / 2, yb - h + 10), (x + w * 2.2, yb - h - 4), (x + w * 2.0, yb - h + 8), (x + w / 2, yb - h + 22)]), wing)
        s.p(path([(x - w * 0.4, yb - h), (x, yb - h - 16), (x + w * 0.4, yb - h)]), "#c8392e" if not night else "#2a1a38")

    # ---------------- framing at the right: a western redcedar, fluted reddish trunk, drooping J-shaped sprays
    cx = 1560
    s.p(path([(cx - 34, H + 10), (cx - 20, 700), (cx - 12, 200), (cx - 6, -10), (cx + 6, -10), (cx + 14, 200), (cx + 26, 700), (cx + 44, H + 10)]), c["bark"])
    s.p(path([(cx - 8, H + 10), (cx - 4, 400), (cx, -10), (cx + 3, -10), (cx + 4, 400), (cx + 8, H + 10)]), c["cedar"], 'fill-opacity="0.35"')
    sp = random.Random(13)
    y = -40.0
    k = 0
    while y < 690:
        L = 110 + min(k, 8) * 18 + sp.uniform(-40, 40)
        for side in (-1, 1):
            if side == 1 and sp.random() < 0.5:
                continue
            Lk = L * (1.0 if side == -1 else sp.uniform(0.3, 0.5))
            droop = sp.uniform(0.18, 0.34)
            # a redcedar branch: it droops from the trunk and its tip turns up (the J); the foliage hangs under it
            # as flat lacy sprays -- rounded hanging masses of varied size along the branch, lit on their sun side

            def bpt(u):
                return (cx + side * Lk * u, y + Lk * droop * math.sin(math.pi * u * 0.8) - 22 * u ** 3)
            pts = [bpt(i / 12) for i in range(5)]  # only the bare stretch next to the trunk shows
            s.p(path([(x_, y_ - 2.5 * (1 - i / 12) - 1) for i, (x_, y_) in enumerate(pts)] +
                     [(x_, y_ + 2.5 * (1 - i / 12) + 1) for i, (x_, y_) in enumerate(pts)][::-1]), c["bark"])
            u = sp.uniform(0.18, 0.3)
            while u < 1.02:
                bx, by = bpt(min(u, 1.0))
                w = sp.uniform(44, 70) * (0.7 + 0.5 * (1 - u))
                h = sp.uniform(22, 40) * (0.8 + 0.4 * (1 - u))
                sh = [(bx - w / 2, by - 6), (bx + w / 2, by - 8), (bx + w * 0.44, by + h * 0.55), (bx + w * 0.18, by + h),
                      (bx - w * 0.16, by + h * 0.92), (bx - w * 0.46, by + h * 0.5)]
                s.p(smooth_path(sh), c["cedar"])
                if sp.random() < 0.0 or u + 0.15 * 160 / max(Lk, 60) >= 1.02:  # lit cap on the tip spray only
                    s.p(smooth_path([(bx - w * 0.1, by - 7), (bx + w / 2, by - 8), (bx + w * 0.44, by + h * 0.4),
                                 (bx + w * 0.15, by + h * 0.2)]), c["cedar_lit"])
                u += sp.uniform(0.09, 0.15) * 160 / max(Lk, 60)
        y += sp.uniform(50, 86)
        k += 1
    return s.text()


if __name__ == "__main__":
    render_set(build, PEAK)
