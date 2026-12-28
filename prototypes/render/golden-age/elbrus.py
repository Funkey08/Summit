"""Mount Elbrus from the Azau valley, as a golden-age travel poster (eve c2).

Run: export GA_OUT=<night>/renders/f-golden-age; nice uv run --with numpy --with pillow --with skia-python python elbrus.py
References: references/elbrus/notes.md (twin snow domes of equal height on a wide saddle, a dark lava-and-ash lower
half, the Azau cable car with red cabins, the Bochki barrel huts, pine and birch in the Azau valley), ref-2 (the
domes from the south), ref-6 (Azau pines); _culture/notes.md (Balkar stone houses with metal roofs, horsemen in
papakha and burka). Poster licence: the viewpoint is lowered into the Azau glade so the valley's pines, a Balkar
farmstead and horses join the domes; the domes are drawn large (the mountain is the hero).
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
from poster import Svg, path, smooth_path, stars, render_all, cumulus

PAL = {
    "noon": dict(
        sky=[(0, "#13348a"), (0.55, "#3270c2"), (1, "#a8cbe8")],
        snow="#fbfbf8", snow_sh="#bfcbe6", snow_mid="#e2e9f5", crown="#4a3a38",
        lava="#4a3c3a", lava2="#3a2e30", ash="#6e5a4e", streak="#d6deee",
        far_hill="#5c6a5a", meadow="#a7a24e", meadow2="#8c8a3e", meadow3="#75743a",
        pine="#24382c", pine2="#1a2a22", birch="#e3b23e", birch2="#b8842a", trunk="#e8e2d4",
        wall="#9a8c7a", wall2="#7a6c5c", roof=["#3f7a5a", "#a8442e", "#4a6a9a"], win=None,
        cable="#2a2a2a", cabin="#c8302a", horse=["#6a3e24", "#2a1e18", "#c8b8a0"], burka="#1e1a1c", light="left"),
    "night": dict(
        sky=[(0, "#050822"), (0.6, "#151a4e"), (1, "#2e3472")],
        snow="#d6dcf6", snow_sh="#7c84c0", snow_mid="#aab2e0", crown="#1a1a36",
        lava="#16162e", lava2="#101026", ash="#1e1e3a", streak="#5a62a0",
        far_hill="#121430", meadow="#22244a", meadow2="#1c1e40", meadow3="#161836",
        pine="#0b0d24", pine2="#08091c", birch="#2e2c48", birch2="#22203c", trunk="#4a4a72",
        wall="#2a2c52", wall2="#1e2044", roof=["#1c2a3c", "#2a1e34", "#1e2440"], win="#ffcf6a",
        cable="#0a0a1c", cabin="#3a2440", horse=["#14142c", "#0c0c22", "#2a2a4a"], burka="#0a0a1c", light="left"),
    "dusk": dict(
        sky=[(0, "#202a6c"), (0.5, "#5e4e9a"), (0.85, "#de8e96"), (1, "#f4bc8e")],
        snow="#ffd8c0", snow_sh="#a890c4", snow_mid="#f2c0b4", crown="#3a2634",
        lava="#2e2232", lava2="#241a28", ash="#4a3440", streak="#c4a0b8",
        far_hill="#3a3048", meadow="#a8784e", meadow2="#8c6044", meadow3="#6e4a3c",
        pine="#1e2030", pine2="#16182a", birch="#e0903a", birch2="#a05a2a", trunk="#d8c0b0",
        wall="#8a6a68", wall2="#6a4e54", roof=["#3a5a52", "#984030", "#4a5280"], win="#ffd27a",
        cable="#1c1420", cabin="#b8382e", horse=["#5a3424", "#241a1a", "#b09888"], burka="#1a1418", light="left"),
}


def dome_ridge():
    """Skyline of the two domes (West left, East right, saddle between), sampled every 8 units."""
    pts = []
    for x in range(-20, 1641, 8):
        # two broad rounded humps (Gaussian bells) on a wide base cone; the saddle about a third of their height down
        # eve c3: a flatter-topped profile (exponent 2.4, not a Gaussian) so the domes read broad, not as bells
        west_g = math.exp(-abs((x - 760) / 170.0) ** 2.4)
        east_g = math.exp(-abs((x - 1080) / (170.0 if x < 1080 else 235.0)) ** 2.4)  # long east shoulder
        base = 640 - 180 * math.exp(-((x - 920) / 650.0) ** 2)
        pts.append((x, base - 230 * west_g - 236 * east_g))
    return pts


def build(mode, W, H):
    c = PAL[mode]
    s = Svg(W, H)
    s.rect(0, 0, W, H, s.vgrad(c["sky"], 0, 700))
    if mode == "night":
        moon = (1240, 170)
        stars(s, random.Random(31), 260, 520, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70)
        s.circle(*moon, 120, s.rgrad([(0, "#c9c3ef", 0.35), (1, "#c9c3ef", 0)], *moon, 120))
        s.circle(*moon, 42, "#fbf3d6")
    elif mode == "noon":
        cumulus(s, 1220, 230, 150, 52, 7, "#ffffff", "#d0dcee", light=-1, flat=0.35, aspect=1.4)

    # ---- the twin domes: smooth white mass over a dark lava base
    rid = dome_ridge()
    md = path(rid + [(1640, 900), (-20, 900)])
    s.p(md, c["lava"])
    mc = s.clip(md)
    s.add(f'<g clip-path="url(#{mc})">')
    # snow mantle: everything above a gently waving snow line (broad cosine lobes, calm)
    sl = [(x, 560 + 22 * math.sin(x / 90.0) + 14 * math.sin(x / 37.0 + 1)) for x in range(-20, 1641, 10)]
    snow_d = smooth_path([(-20, 0)] + sl + [(1640, 0)])
    s.p(snow_d, c["snow"])
    sc_ = s.clip(snow_d)
    s.add(f'<g clip-path="url(#{sc_})">')
    # the saddle's broad south slope: one solid mid-tone trough falling from the saddle and widening (breaks the
    # plain lit field; edges smooth, no translucent overlay)
    s.p("M925,300 C900,360 860,440 800,560 C860,580 1000,585 1090,560 C1020,460 960,380 925,300 Z", c["snow_mid"])
    # shade (lit from the left): the West dome's east face is only a wedge on the saddle slope under the skyline;
    # the East dome carries one broad shaded east face (two equal lit lobes read as a pair of bulbs)
    rid_pts = [p for p in rid if 760 <= p[0] <= 935]
    s.p(smooth_path(rid_pts + [(940, 300), (918, 350), (880, 336), (830, 292), (790, 258)]), c["snow_sh"])
    s.p(f"M1084,226 C1170,280 1240,420 1226,700 L1700,700 L1700,226 Z", c["snow_sh"])
    # the West dome's dark rock crown and the East dome's outcrops (anchored at the skyline)
    s.p(path([(726, 250), (744, 238), (770, 232), (792, 240), (800, 254), (782, 254), (770, 266), (750, 260), (736, 266)]), c["crown"])
    def _sky(xq):  # eve c3: outcrops seated on the (reshaped) skyline, tops clipped by the dome
        return min(rid, key=lambda p: abs(p[0] - xq))[1]
    for (x0, w, h) in [(1128, 30, 26), (1166, 26, 24), (1196, 22, 30)]:
        y0 = _sky(x0) - 3
        s.p(path([(x0, y0), (x0 + w, y0 + 4), (x0 + w * 0.7, y0 + h), (x0 + w * 0.2, y0 + h * 0.8)]), c["crown"])
    s.add("</g>")
    # eve c4 (lead: the lava band is plain): the band's sunlit facets -- under each dome's lit face a broad zone of
    # paler ash scree whose lower edge waves and whose right edge falls along the fall line (lit from the left,
    # like the snow faces above); the shaded sides stay dark lava (thin ledges read as worms, so: big shapes)
    def _sly(x):
        return 560 + 22 * math.sin(x / 90.0) + 14 * math.sin(x / 37.0 + 1)
    for (xa, xb, drop, ph) in [(-20, 770, 56, 0.4)]:  # a second zone under the East dome read as a pasted box
        top_ = [(x, _sly(x) + 2) for x in range(xa, xb + 1, 8)]
        bot_ = [(x, _sly(x) + drop + 10 * math.sin(x / 47.0 + ph) + 6 * math.sin(x / 19.0 + ph))
                for x in range(xa, xb - 60, 8)]
        s.p(path(top_ + [(xb - 60, _sly(xb - 60) + drop + 18)] + bot_[::-1]), c["ash"])
    # lava base: a darker ash band low down (snow-streak posts dropped: they read as hanging sticks)
    s.p(smooth_path([(-20, 640), (300, 620), (700, 650), (1100, 630), (1640, 646), (1640, 700), (-20, 700)]), c["lava2"])
    s.add("</g>")

    # ---- cable car: from the valley at the right up to the Mir station and the Bochki barrel huts on the slope
    mir = (1290, 616)
    bochki = (1150, 592)
    if mode == "night":
        s.circle(mir[0], mir[1] - 10, 40, s.rgrad([(0, c["win"], 0.35), (1, c["win"], 0)], mir[0], mir[1] - 10, 40))
    # Mir station: a blocky 2-3 storey concrete-and-glass building
    s.rect(mir[0] - 26, mir[1] - 22, 52, 22, "#b8b8b0" if mode == "noon" else c["wall"])
    s.rect(mir[0] - 26, mir[1] - 22, 52, 5, "#6a7a8a" if mode == "noon" else c["wall2"])
    for k in range(4):
        s.rect(mir[0] - 20 + k * 12, mir[1] - 14, 7, 6, c["win"] or "#5a6a7a")
    # Bochki: barrel huts lying on a levelled rock shelf (rounded cylinders, lit top, a ground shadow)
    s.p(smooth_path([(bochki[0] - 60, bochki[1] + 6), (bochki[0] - 20, bochki[1] - 2), (bochki[0] + 40, bochki[1] - 4),
                     (bochki[0] + 70, bochki[1] + 6), (bochki[0], bochki[1] + 12)]), c["lava2"])
    for k, (dx, dy) in enumerate([(-38, 0), (-12, -4), (14, -2), (40, -5), (-24, 9), (4, 8)]):
        bx, by = bochki[0] + dx, bochki[1] + dy
        body = "#d8d4cc" if mode == "noon" else c["wall"]
        s.p(f"M{bx - 10},{by - 12} L{bx + 10},{by - 12} A5,6 0 0 1 {bx + 10},{by} L{bx - 10},{by} A5,6 0 0 1 {bx - 10},{by - 12} Z", body)
        s.rect(bx - 10, by - 6, 20, 6, "#9a968c" if mode == "noon" else c["wall2"])
        if c["win"] and k % 2 == 0:
            s.rect(bx - 2, by - 10, 4, 4, c["win"])
    # the cable line falls toward the valley at the lower right; pylons on the slope
    line = [(mir[0] + 20, mir[1] - 20), (1600, 760)]
    s.add(f'<path d="M{line[0][0]},{line[0][1]} Q1440,{mir[1] + 30} {line[1][0]},{line[1][1]}" stroke="{c["cable"]}" stroke-width="1.6" fill="none"/>')
    for (px, py, ph) in [(1380, 640, 40), (1500, 700, 56)]:
        s.p(path([(px - 6, py), (px - 1.5, py - ph), (px + 1.5, py - ph), (px + 6, py)]), c["cable"])
        s.rect(px - 8, py - ph - 3, 16, 3, c["cable"])
    for (gx, gy) in [(1335, 600), (1455, 661)]:
        s.add(f'<path d="M{gx},{gy} L{gx},{gy + 8}" stroke="{c["cable"]}" stroke-width="1.4"/>')
        s.rect(gx - 9, gy + 8, 18, 14, c["cabin"])
        s.rect(gx - 6, gy + 11, 12, 5, c["win"] or "#e8eef4")

    # ---- the Azau valley: a dark pine forest band with birch gold, then the glade
    fr = random.Random(4)
    ftop = []
    x = -20.0
    while x < 1650:
        ftop.append((x, 700 + 10 * math.sin(x / 120.0)))
        ftop.append((x + 9, 700 + 10 * math.sin(x / 120.0) - fr.uniform(22, 44)))
        x += 18
    s.p(path(ftop + [(1650, 1100), (-20, 1100)]), c["pine"])
    # a nearer, darker tier of spires below the first (depth in the forest band instead of one flat wall)
    ftop2 = []
    x = -20.0
    while x < 1650:
        base2 = 752 + 8 * math.sin(x / 90.0 + 1)
        ftop2.append((x, base2))
        ftop2.append((x + 11, base2 - fr.uniform(26, 50)))
        x += 22
    s.p(path(ftop2 + [(1650, 1100), (-20, 1100)]), c["pine2"])
    for k in range(0):  # birch blobs dropped (read as balls stuck on the forest top)
        bx = fr.uniform(60, 1560)
        by = 730 + fr.uniform(-4, 10)
        cumulus(s, bx, by - 20, 26, 20, k, c["birch"], c["birch2"], light=-1, flat=0.25, aspect=0.8)
    # meadow glade with a lane
    s.p(smooth_path([(-20, 790), (400, 770), (900, 784), (1300, 772), (1650, 790)], close=False) + " L1650,1100 L-20,1100 Z", c["meadow"])
    s.p(smooth_path([(-20, 880), (500, 866), (1100, 884), (1650, 870)], close=False) + " L1650,1100 L-20,1100 Z", c["meadow2"])
    s.p(smooth_path([(-20, 960), (700, 950), (1650, 958)], close=False) + " L1650,1100 L-20,1100 Z", c["meadow3"])
    s.p("M560,1100 C600,960 720,860 900,800 L920,802 C760,870 680,960 680,1100 Z", c["meadow3"])

    # ---- a Balkar farmstead: stone houses with metal roofs, a hay stack, birches between
    def house(x, y, w, h, roof, shade_right=True):
        s.rect(x, y - h, w, h, c["wall"])
        s.rect(x + w * 0.68, y - h, w * 0.32, h, c["wall2"])
        s.p(path([(x - 5, y - h + 1), (x + w + 5, y - h + 1), (x + w - 6, y - h - h * 0.5), (x + 6, y - h - h * 0.5)]), roof)
        s.rect(x + w * 0.15, y - h * 0.62, w * 0.14, h * 0.3, c["win"] or "#3a3030")
        s.rect(x + w * 0.42, y - h * 0.62, w * 0.14, h * 0.3, c["win"] or "#3a3030")
    s.p(smooth_path([(940, 812), (1010, 800), (1150, 802), (1210, 814), (1080, 822)]), c["meadow2"])
    house(980, 810, 70, 40, c["roof"][0])
    house(1070, 806, 90, 48, c["roof"][1])
    house(1180, 818, 56, 34, c["roof"][2])
    if c["win"]:
        s.circle(1110, 790, 120, s.rgrad([(0, c["win"], 0.14), (1, c["win"], 0)], 1110, 790, 120))
    # hay stack
    s.p("M1240,822 C1240,790 1270,782 1282,800 C1290,806 1292,816 1290,822 Z", c["birch2"] if mode != "night" else c["meadow3"])
    # birches at the glade's edge beside the farmstead (white trunks, gold autumn crowns, grounded) and a rail fence
    for (bx, by, h) in [(1250, 840, 120), (1300, 850, 150), (1352, 842, 110), (880, 822, 96)]:
        s.p(path([(bx - 3, by), (bx + 3, by), (bx + 1.5, by - h * 0.75), (bx - 1.5, by - h * 0.75)]), c["trunk"])
        cumulus(s, bx, by - h * 0.74, h * 0.26, h * 0.3, int(bx), c["birch"], c["birch2"], light=-1, flat=0.25, aspect=0.75)
        s.p(smooth_path([(bx - 16, by + 1), (bx, by - 2), (bx + 22, by + 1), (bx + 4, by + 4)]), c["meadow3"])
    fence = c["horse"][1] if mode != "night" else c["pine2"]
    for k in range(6):
        fx = 1100 + k * 40
        fy = 880 + k * 4
        s.rect(fx - 1.5, fy - 26, 3, 26, fence)
    s.add(f'<path d="M1100,{880 - 20} L{1100 + 5 * 40},{880 + 20 - 20}" stroke="{fence}" stroke-width="2.4"/>')
    s.add(f'<path d="M1100,{880 - 10} L{1100 + 5 * 40},{880 + 20 - 10}" stroke="{fence}" stroke-width="2.4"/>')
    # horses grazing in the glade, a horseman in papakha and burka
    def horse(x, y, sc, col, flip=False):
        f = -1 if flip else 1
        s.add(f'<g transform="translate({x},{y}) scale({sc * f},{sc})">')
        s.p("M-22,-30 C-22,-40 -10,-42 8,-42 C18,-42 22,-38 22,-30 L20,-22 C6,-20 -10,-20 -20,-22 Z", col)
        s.p("M14,-40 C20,-50 26,-58 32,-60 L38,-54 C34,-50 26,-44 22,-34 Z", col)
        s.p("M30,-61 L42,-54 L40,-49 L33,-52 Z", col)
        for lx in (-18, -13, 12, 17):
            s.rect(lx, -23, 3.2, 23, col)
        s.p("M-22,-36 C-30,-30 -30,-20 -27,-12 L-25,-12 C-26,-20 -25,-28 -20,-32 Z", c["horse"][1])
        s.add("</g>")
    horse(520, 900, 1.25, c["horse"][0])
    horse(640, 884, 1.05, c["horse"][1], flip=True)
    horse(330, 930, 1.4, c["horse"][2] if mode == "noon" else c["horse"][0])
    # the horseman (papakha hat, felt burka cloak) beside the near horse
    hx, hy = 420, 936
    s.p(path([(hx - 14, hy), (hx - 8, hy - 52), (hx + 8, hy - 52), (hx + 14, hy)]), c["burka"])
    s.circle(hx, hy - 58, 7, "#c89a78" if mode == "noon" else c["burka"])
    s.p(path([(hx - 9, hy - 62), (hx + 9, hy - 62), (hx + 8, hy - 74), (hx - 8, hy - 74)]), "#ece6da" if mode == "noon" else c["wall2"])
    # a tall pine framing the right edge (Pinus sylvestris hamata: flat-topped crown in layers, orange upper trunk)
    # a grey schist outcrop in the left of the glade with two Caucasian tur (heavy back-curved horns; bigger than
    # true), lit from the left with a shade side and a ground shadow
    rock = {"noon": ("#8a8478", "#6a645a"), "night": ("#2a2c50", "#1c1e40"), "dusk": ("#7a5a5a", "#5a4048")}[mode]
    ox, oy = 150, 872
    s.p(smooth_path([(ox - 90, oy + 6), (ox - 20, oy - 4), (ox + 80, oy - 2), (ox + 120, oy + 8), (ox + 10, oy + 14)]), c["meadow3"])
    s.p(path([(ox - 80, oy + 4), (ox - 62, oy - 40), (ox - 20, oy - 62), (ox + 30, oy - 58), (ox + 70, oy - 30), (ox + 100, oy + 6)]), rock[0])
    s.p(path([(ox + 30, oy - 58), (ox + 70, oy - 30), (ox + 100, oy + 6), (ox + 18, oy + 6), (ox + 22, oy - 30)]), rock[1])
    tur = {"noon": ("#7a5a3a", "#4a3422"), "night": ("#141430", "#0c0c22"), "dusk": ("#5a3a2e", "#30201c")}[mode]

    def tur_(x, y, sc, flip):
        f = -1 if flip else 1
        s.add(f'<g transform="translate({x},{y}) scale({sc * f},{sc})">')
        s.p("M-16,-22 C-16,-30 -6,-32 8,-31 C16,-30 19,-26 18,-20 L16,-14 C4,-12 -8,-12 -14,-14 Z", tur[0])
        for lx in (-13, -9, 10, 14):
            s.rect(lx, -15, 2.6, 15, tur[1])
        s.p("M14,-30 L24,-36 L28,-30 L20,-24 Z", tur[0])                      # head
        s.p("M22,-36 C20,-46 10,-50 4,-44 C10,-46 16,-42 19,-34 Z", tur[1])    # horn curving back
        s.add("</g>")
    tur_(ox - 18, oy - 59, 1.3, False)
    tur_(ox + 58, oy - 38, 1.0, False)
    # a lammergeier soaring past the East dome and two choughs (the notes' birds; bigger than true)
    bird = {"noon": "#2a2226", "night": "#0a0a1c", "dusk": "#241a22"}[mode]
    for (bx, by, sc) in [(1180, 360, 1.6), (1090, 410, 0.7), (1130, 395, 0.6)]:
        s.p(f"M{bx - 16 * sc},{by - 2 * sc} Q{bx - 7 * sc},{by - 7 * sc} {bx},{by} Q{bx + 7 * sc},{by - 7 * sc} {bx + 16 * sc},{by - 3 * sc} "
            f"Q{bx + 7 * sc},{by - 3 * sc} {bx},{by + 3 * sc} Q{bx - 7 * sc},{by - 2 * sc} {bx - 16 * sc},{by - 2 * sc} Z", bird)
    # (a tall framing pine at the right edge was dropped: a bare pole cut by the frame, its crown against the dome)
    return s.text()
    tx, ty = 1520, 1000
    s.p(f"M{tx - 9},{ty + 30} L{tx - 5},{ty - 330} L{tx + 5},{ty - 330} L{tx + 10},{ty + 30} Z", "#8a4a2a" if mode == "noon" else c["pine2"])
    for (dx, dy, rx, ry) in [(-60, -330, 110, 32), (40, -370, 120, 34), (-20, -420, 100, 30), (70, -280, 80, 24), (-90, -250, 70, 22)]:
        rr = random.Random(int(dx * 7 + dy))
        top = [(tx + dx - rx, ty + dy + ry * 0.3)]
        for k in range(1, 8):
            t = k / 8
            top.append((tx + dx - rx + 2 * rx * t, ty + dy - ry * math.sin(math.pi * t) ** 0.6 * rr.uniform(0.75, 1.05)))
        top.append((tx + dx + rx, ty + dy + ry * 0.3))
        s.p(smooth_path(top, close=False) + f" L{tx + dx + rx * 0.7:.1f},{ty + dy + ry * 0.5:.1f} L{tx + dx - rx * 0.7:.1f},{ty + dy + ry * 0.55:.1f} Z", c["pine"])
    return s.text()


if __name__ == "__main__":
    if "GA_OUT" not in os.environ:
        sys.exit("export GA_OUT=<night>/renders/f-golden-age first")
    t = render_all(build, "elbrus", "dusk", frame=(1.15, 700))  # the domes larger and right of centre (hero)
    print("mean s", sum(t) / len(t))
