"""K2 from Concordia, as a golden-age travel poster (eve c2).

Run: export GA_OUT=<night>/renders/f-golden-age; nice uv run --with numpy --with pillow --with skia-python python k2.py
References: references/k2/notes.md, ref-1/ref-3 (the pyramid at the head of the Godwin-Austen Glacier framed by the
dark bedded walls of Marble Peak (left) and Broad Peak's flank (right)), ref-2/ref-5 (Concordia camp on the rubble),
ref-6 (sunset on the pyramid, walls black); _culture/notes.md (tents, Balti porters in pakol caps, Pakistani flag).
Skyline hand-traced from ref-3 in frame units (summit at ~58% of the width; the left wall is lowered under the title
sky, poster licence).
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
from poster import Svg, path, smooth_path, stars, render_all, cloud_mass

PAL = {
    "noon": dict(
        sky=[(0, "#12307e"), (0.55, "#2f62b4"), (1, "#9cbfe2")],
        k2=["#fbfbf6", "#c3cfe8", "#8e96b0", "#6c7290"], far=["#e8eef8", "#a9b8d8"],
        wall=["#4a3c36", "#33292a", "#5e4c42"], wsnow=["#eef2f8", "#b4c0dc"],
        ice=["#eef3f8", "#c9d6e6", "#a7b6cc"], mor=["#5a4e48", "#463c38"], rub=["#6a5c52", "#4c4240", "#352e30"],
        tents=["#f2c230", "#e8742a", "#3e9a50", "#e8a83a"], mess="#2f62a4", win=None, light="left",
        porter=["#8a7a62", "#c8b898", "#4a3a2e", "#3a2a22"], cloud=("#f6f8fc", "#c6d2e8")),
    "night": dict(
        sky=[(0, "#050722"), (0.6, "#141a4c"), (1, "#2c3270")],
        k2=["#d4dcf6", "#7c86c0", "#4a5084", "#3a3f70"], far=["#9aa4d8", "#5a62a0"],
        wall=["#14142e", "#0c0c22", "#1c1c3a"], wsnow=["#6a72aa", "#454c84"],
        ice=["#5a64a0", "#444c88", "#363d74"], mor=["#1e1e3c", "#18183a"], rub=["#1c1c3a", "#15152e", "#0e0e24"],
        tents=["#ffcf6a", "#ffb85a", "#e8c070", "#ffd27a"], mess="#ffc06a", win="#ffcf6a", light="left",
        porter=["#1a1a36", "#1a1a36", "#121230", "#121230"], cloud=("#8a92c8", "#565e98")),
    "dawn": dict(
        sky=[(0, "#1c2464"), (0.5, "#5a4c96"), (0.85, "#d8889a"), (1, "#f2b48a")],
        k2=["#ffcfa8", "#b892b8", "#7c5a7c", "#5e4466"], far=["#f4bca8", "#9a80b0"],
        wall=["#241c2c", "#181424", "#30243a"], wsnow=["#8a7aa8", "#605480"],
        ice=["#c8b4d0", "#9c8cb4", "#7a6c98"], mor=["#3a2c3a", "#2c2232"], rub=["#40303a", "#30242e", "#221a26"],
        tents=["#f0b030", "#e0682a", "#3e8a58", "#e8a040"], mess="#34589a", win="#ffd27a", light="left",
        porter=["#5a4448", "#8a7070", "#30222a", "#281c22"], cloud=("#ffd8c4", "#a88ab4")),
}

SX, SY = 930, 196          # K2's summit (frame units)
VX, VY = 960, 650          # glacier vanishing point at the pyramid's foot


def build(mode, W, H):
    c = PAL[mode]
    s = Svg(W, H)
    lit_left = c["light"] == "left"
    s.rect(0, 0, W, H, s.vgrad(c["sky"], 0, 660))
    if mode == "night":
        moon = (1290, 120)
        stars(s, random.Random(21), 260, 520, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70)
        s.circle(*moon, 120, s.rgrad([(0, "#c9c3ef", 0.35), (1, "#c9c3ef", 0)], *moon, 120))
        s.circle(*moon, 42, "#fbf3d6")

    # ---- far: Gasherbrum light, low snowy summits peeping in the gap right of the pyramid
    far = [(1080, 660), (1110, 470), (1150, 430), (1185, 452), (1215, 418), (1250, 470), (1290, 660)]
    s.p(path(far), c["far"][0])
    s.p(path([(1150, 430), (1160, 500), (1185, 560), (1200, 660), (1290, 660), (1250, 470), (1215, 418), (1185, 452)]),
        c["far"][1])

    # ---- K2: a steep near-symmetric pyramid; the Shoulder a step on the right (Abruzzi) ridge
    left = [(SX, SY), (900, 228), (872, 262), (838, 300), (800, 346), (760, 398), (716, 452), (672, 506), (628, 560),
            (590, 620), (560, 680)]
    right = [(SX, SY), (958, 222), (990, 256), (1024, 290), (1054, 318), (1080, 334), (1112, 342), (1140, 350),
             (1164, 372), (1200, 420), (1236, 470), (1270, 530), (1310, 600), (1350, 680)]
    kd = path(left[::-1] + right[1:])
    s.p(kd, c["k2"][0])
    kc = s.clip(kd)
    s.add(f'<g clip-path="url(#{kc})">')
    # shade side: the east (right) face in shade, bounded by a stepped fall line from the summit
    fall = [(SX, SY), (944, 260), (950, 330), (962, 400), (966, 470), (980, 560), (990, 700)]
    shade = fall + [(1400, 700), (1400, SY - 10)]
    s.p(path(shade if lit_left else [(SX, SY)] + fall[1:] + [(400, 700), (400, SY - 10)]), c["k2"][1])
    # a broad second face on the lit side (the south face's west spur): one solid mid step, edges on the ridge/foot
    mid = {"noon": "#e4eaf5", "night": "#a8b0de", "dawn": "#eab4a8"}[mode]
    s.p(path([(838, 300), (852, 360), (846, 440), (826, 530), (800, 700), (640, 700), (716, 452), (800, 346)]), mid)
    # rock: the summit rock band on the shaded east face only (from the fall line to the right skyline, ragged,
    # uneven thickness), and the Bottleneck seracs under the summit
    rb_top = [(946, 286), (970, 280), (996, 290), (1020, 286), (1046, 300), (1070, 304), (1100, 330)]
    rb_bot = [(1100, 352), (1066, 326), (1040, 322), (1016, 306), (992, 312), (968, 300), (948, 308)]
    s.p(path(rb_top + rb_bot), c["k2"][2])
    s.p(path([(946, 320), (980, 330), (1010, 352), (980, 356), (950, 346)]), c["k2"][2])
    s.p(path([(944, 236), (972, 246), (980, 256), (950, 254), (938, 248)]), c["k2"][1])
    s.add("</g>")

    # ---- the valley walls: dark, steeply bedded rock, a snow mantle along the crest and short couloirs from it
    def crest_y(pts, x):
        top = pts[1:-1]
        for (x0, y0), (x1, y1) in zip(top, top[1:]):
            if min(x0, x1) <= x <= max(x0, x1) and x0 != x1:
                return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
        return None

    def wall(pts, seed, lean, couloirs):
        d = path(pts)
        s.p(d, c["wall"][0])
        cid = s.clip(d)
        s.add(f'<g clip-path="url(#{cid})">')
        g = random.Random(seed)
        xs = [p[0] for p in pts]
        x_lo, x_hi = min(xs), max(xs)
        span = x_hi - x_lo + 100
        y = 150.0
        while y < 1000:
            th = g.uniform(14, 34)
            s.p(path([(x_lo - 50, y), (x_hi + 50, y + lean * span), (x_hi + 50, y + th + lean * span), (x_lo - 50, y + th)]),
                c["wall"][2] if g.random() < 0.5 else c["wall"][1])
            y += g.uniform(70, 130)
        # snow mantle under the crest: broad cosine lobes, depth varying slowly (calm, never spiky)
        top, bot = [], []
        x = x_lo
        while x <= x_hi:
            cy = crest_y(pts, x)
            if cy is not None:
                dep = 26 + 18 * math.sin(x / 61.0 + seed) + 10 * math.sin(x / 23.0)
                top.append((x, cy - 4))
                bot.append((x, cy + max(8.0, dep)))
            x += 6
        s.p(smooth_path(top + bot[::-1]), c["wsnow"][0])
        # couloirs: start in the mantle, narrow at the top, a blunt foot, down the fall line
        for (x0, ln) in []:  # couloirs dropped: straight streaks read as hanging posts at app size
            cy = crest_y(pts, x0)
            if cy is None:
                continue
            y0 = cy + 14
            w0, w1 = g.uniform(3, 5), g.uniform(10, 16)
            sk = lean * -ln * 0.6
            s.p(path([(x0 - w0, y0), (x0 + w0, y0), (x0 + sk + w1 * 0.7, y0 + ln), (x0 + sk + w1 * 0.1, y0 + ln + 6),
                      (x0 + sk - w1 * 0.7, y0 + ln - 2)]), c["wsnow"][1])
        s.add("</g>")

    # left: Marble/Crystal Peak, falling from the left edge (kept under the title sky) to the pyramid's foot
    lw = [(-10, 1100), (-10, 400), (60, 372), (140, 352), (210, 362), (280, 392), (360, 430), (440, 470), (520, 508),
          (600, 540), (680, 572), (760, 604), (840, 632), (900, 648), (950, 658), (990, 664), (990, 1100)]
    # right: Broad Peak's west flank, high at the right edge (snowy top), buttresses falling to the glacier
    rw = [(1640, 1100), (1640, 236), (1580, 256), (1540, 300), (1490, 360), (1440, 420), (1400, 472), (1350, 520),
          (1290, 560), (1220, 596), (1140, 626), (1060, 646), (1000, 654), (940, 660), (880, 666), (880, 1100)]
    wall(rw, 31, -0.2, [(1250, 120), (1330, 150), (1420, 130), (1510, 170)])
    wall(lw, 17, 0.24, [(110, 170), (240, 150), (380, 130), (520, 110)])
    # the pyramid's foot is hidden where the two walls overlap (left wall drawn over the right one)

    # ---- the Godwin-Austen Glacier: white ice striped by dark medial moraines converging on the pyramid
    gl_top = 652
    s.p(path([(880, 668), (990, 668), (1640, 760), (1640, 1100), (-10, 1100), (-10, 760)]), c["ice"][0])
    # transverse hummock swells: broad shade bands with a wavy lit top across the glacier, larger when nearer
    for (y0, amp, per, sd) in []:  # swells dropped: full-width wavy bands read as zebra/water
        top = [(x, y0 + amp * math.sin(x / per * 2 + sd) + amp * 0.5 * math.sin(x / (per * 0.37) + sd)) for x in range(-20, 1641, 16)]
        bot = [(x, y + amp * 2.2 + 8) for (x, y) in top]
        s.p(smooth_path(top + bot[::-1]), c["ice"][1])
    # medial moraines: three dark rubble stripes of uneven width that start at different distances and wander
    # as they run toward the viewer (never all meeting in one point); lateral moraines along both walls' feet
    # eve c3 (lead: flat white glacier with ruler-straight converging stripes read schematic/empty): the Baltoro as
    # a living foreground -- stone-covered ice in warm greys. Each medial moraine is a debris belt with lumpy edges
    # that widens toward the viewer and bends with the valley, a darker rubble core wandering inside it; broad
    # lumpy lateral moraines hide the glacier's straight edges along both walls; stones on the debris.
    deb = {"noon": ["#c9c0b4", "#aa9f92", "#8a7e72"], "night": ["#3e4274", "#34386a", "#2a2d5a"],
           "dawn": ["#b49cae", "#9a8296", "#7e687c"]}[mode]
    stones = []

    def belt(cen, widths, col, seed, jit=0.22):
        g = random.Random(seed)
        lft, rgt = [], []
        for (x, y), w in zip(cen, widths):
            lft.append((x - w / 2 * (1 + g.uniform(-jit, jit)), y))
            rgt.append((x + w / 2 * (1 + g.uniform(-jit, jit)), y))
        s.p(smooth_path(lft + rgt[::-1]), col)

    # (the outer belts join from the side glaciers below the pyramid's foot, so the three never meet in one point)
    # eve c4 (lead: the stripes still converged symmetrically on one point): the belts follow ONE valley centreline
    # with the Baltoro's S-bend (left below the pyramid, back right toward Concordia), offset from it by uneven
    # amounts that grow with perspective; the outer belts join from the side glaciers at different distances
    def clx(t):
        return 930 - 210 * math.sin(math.pi * t) + 90 * math.sin(2 * math.pi * t)
    mid_cen = []
    for (off, wb, sd, ts) in [(-0.95, 150, 1, 0.1), (0.12, 84, 2, 0.0), (1.08, 210, 3, 0.2)]:
        y0 = 664
        yb = 990
        n = 24
        cen, wd, core, cw = [], [], [], []
        for k in range(n + 1):
            t = ts + (1 - ts) * k / n
            u = k / n
            spread = 30 + 560 * t ** 1.25
            x = clx(t) + off * spread + 18 * u * math.sin(u * 7.5 + sd) + (-70 * math.sin(math.pi * u) if sd == 1 else 0)
            y = y0 + (yb - y0) * t ** 1.6
            cen.append((x, y))
            wd.append(3 + wb * t ** 1.3 * (0.85 + 0.25 * math.sin(t * 9 + sd)))
            core.append((x + wb * 0.26 * t * math.sin(t * 10 + sd * 2), y))
            cw.append(1.5 + wb * 0.3 * t ** 1.6 * (0.55 + 0.6 * abs(math.sin(t * 8.3 + sd))))
        if sd == 2:
            mid_cen = cen
        belt(cen, wd, deb[0], 40 + sd)
        belt(core, cw, c["mor"][0], 50 + sd, 0.35)
        g = random.Random(60 + sd)
        for _ in range(26):
            t = g.uniform(0.25, 1.0)
            k = min(n, int(t * n))
            stones.append((cen[k][0] + g.uniform(-0.42, 0.42) * wd[k], cen[k][1] + g.uniform(-4, 4), 2 + 9 * t ** 1.4))
    for (x0, y0, xb, wb, bend, sd) in []:  # eve c3 fan (converged on the pyramid), replaced above
        yb = 990
        n = 22
        cen, wd, core, cw = [], [], [], []
        for k in range(n + 1):
            t = k / n
            x = x0 + (xb - x0) * t + bend * math.sin(math.pi * t) + 26 * t * math.sin(t * 7.5 + sd) + 46 * t * math.sin(2 * math.pi * t + sd)
            y = y0 + (yb - y0) * t ** 1.6
            cen.append((x, y))
            wd.append(3 + wb * t ** 1.3 * (0.85 + 0.25 * math.sin(t * 9 + sd)))
            core.append((x + wb * 0.26 * t * math.sin(t * 10 + sd * 2), y))
            cw.append(1.5 + wb * 0.3 * t ** 1.6 * (0.55 + 0.6 * abs(math.sin(t * 8.3 + sd))))
        belt(cen, wd, deb[0], 40 + sd)
        belt(core, cw, c["mor"][0], 50 + sd, 0.35)
        g = random.Random(60 + sd)
        for _ in range(26):
            t = g.uniform(0.25, 1.0)
            k = min(n, int(t * n))
            stones.append((cen[k][0] + g.uniform(-0.42, 0.42) * wd[k], cen[k][1] + g.uniform(-4, 4), 2 + 9 * t ** 1.4))
    # lateral moraines: broad lumpy belts along each wall foot (the ice edge underneath was a ruled line)
    lt = [(x, 760 + (668 - 760) * (x + 10) / 890 - 3) for x in range(-20, 891, 30)]
    lb = [(x, y + 6 + 120 * ((880 - x) / 900) ** 1.5 + 10 * math.sin(x / 37.0) + 6 * math.sin(x / 13.0)) for x, y in lt]
    s.p(smooth_path(lt + lb[::-1]), deb[1])
    rt = [(x, 668 + (760 - 668) * (x - 990) / 650 - 3) for x in range(980, 1661, 30)]
    rbm = [(x, y + 6 + 110 * ((x - 980) / 660) ** 1.5 + 9 * math.sin(x / 41.0) + 5 * math.sin(x / 11.0)) for x, y in rt]
    s.p(smooth_path(rt + rbm[::-1]), deb[1])
    g = random.Random(71)
    for _ in range(40):
        x = g.uniform(-10, 860)
        f = (880 - x) / 900
        stones.append((x, 760 + (668 - 760) * (x + 10) / 890 + g.uniform(4, 100 * f ** 1.5 + 6), 2 + 10 * f ** 1.4))
        x = g.uniform(1000, 1640)
        f = (x - 980) / 660
        stones.append((x, 668 + (760 - 668) * (x - 990) / 650 + g.uniform(4, 95 * f ** 1.5 + 6), 2 + 10 * f ** 1.4))
    for (x, y, w) in stones:
        s.p(path([(x - w, y), (x - w * 0.6, y - w * 0.45), (x + w * 0.5, y - w * 0.5), (x + w, y)]), deb[2])
    # small ice pinnacles in the clean-ice ribbons between the belts (mid distance, sized for their depth)
    for (x, y, h, w) in [(812, 730, 30, 18), (840, 736, 22, 13), (1092, 748, 36, 21), (1122, 754, 26, 15),
                         (600, 792, 50, 30), (640, 800, 36, 22)]:
        # eve c3: seracs with a notched, stepped top (plain triangles read as flags)
        s.p(path([(x - w, y), (x - w * 0.8, y - h * 0.55), (x - w * 0.45, y - h * 0.62), (x - w * 0.3, y - h),
                  (x + w * 0.05, y - h * 0.82), (x + w * 0.3, y - h * 0.86), (x + w * 0.55, y - h * 0.45), (x + w, y)]), c["ice"][1])
        s.p(path([(x + w * 0.05, y - h * 0.82), (x + w * 0.3, y - h * 0.86), (x + w * 0.55, y - h * 0.45), (x + w, y),
                  (x + w * 0.12, y), (x + w * 0.02, y - h * 0.4)]), c["ice"][2])
    # ice cliffs: shaded faces of the hummocks across the mid glacier (horizontal lenses with a lit top)
    # (ice-cliff lenses dropped: flat lenses on the glacier read as stickers)
    gi = random.Random(9)
    for k in range(0):
        x = gi.uniform(0, 1600)
        y = gi.uniform(760, 900)
        w = gi.uniform(40, 110) * (y - 640) / 200
        s.p(smooth_path([(x - w, y), (x - w * 0.4, y - w * 0.18), (x + w * 0.3, y - w * 0.22), (x + w, y)], close=False)
            + " Z", c["ice"][1])
    # ice sails: pale pinnacles on the mid glacier, shaded on one side (5-30 m; big ones nearer)
    for (x, y, h, w) in [(470, 872, 120, 46), (1250, 866, 136, 50), (1320, 872, 80, 30)]:
        # eve c3: stepped seracs in the ice's shade tones (white-bodied fins showed only their blue side: sails)
        s.p(path([(x - w, y), (x - w * 0.85, y - h * 0.5), (x - w * 0.5, y - h * 0.58), (x - w * 0.32, y - h),
                  (x + w * 0.02, y - h * 0.8), (x + w * 0.28, y - h * 0.84), (x + w * 0.6, y - h * 0.4), (x + w, y)]), c["ice"][1])
        s.p(path([(x + w * 0.02, y - h * 0.8), (x + w * 0.28, y - h * 0.84), (x + w * 0.6, y - h * 0.4), (x + w, y),
                  (x + w * 0.1, y), (x - w * 0.02, y - h * 0.38)]), c["ice"][2] if lit_left else c["ice"][1])

    # ---- Concordia: rubble hummocks in front; a calm, dark rubble band at the frame foot
    rub = [(x, 900 + 18 * math.sin(x / 140.0) + 10 * math.sin(x / 47.0)) for x in range(-20, 1641, 20)]
    s.p(path(rub + [(1640, H + 10), (-20, H + 10)]), c["rub"][0])
    rub2 = [(x, 950 + 10 * math.sin(x / 90.0 + 1)) for x in range(-20, 1641, 20)]
    s.p(path(rub2 + [(1640, H + 10), (-20, H + 10)]), c["rub"][1])
    # stones on the hummock tops (a few flat slabs, uneven sizes)
    st = random.Random(5)
    for k in range(40):
        x = st.uniform(0, 1600)
        y = 905 + 18 * math.sin(x / 140.0) + 10 * math.sin(x / 47.0) + st.uniform(4, 40)
        w = st.uniform(5, 16)
        s.p(path([(x - w, y), (x - w * 0.6, y - w * 0.45), (x + w * 0.5, y - w * 0.5), (x + w, y)]), c["rub"][2])

    # ---- the camp on the rubble: dome tents in yellow/orange/green, a blue mess tent, a stone windbreak, the
    # Pakistani flag on a pole, and Balti porters with loads (all a little bigger than true, poster licence)
    def tent(x, y, w, col, lit):
        h = w * 0.6
        s.p(f"M{x - w / 2},{y} C{x - w / 2},{y - h * 1.2} {x + w / 2},{y - h * 1.2} {x + w / 2},{y} Z", col)
        # shade half (one flat darker tone), door, ground shadow
        s.p(f"M{x},{y - h * 0.9} C{x + w * 0.3},{y - h * 0.88} {x + w / 2},{y - h * 0.5} {x + w / 2},{y} L{x},{y} Z"
            if lit_left else f"M{x},{y - h * 0.9} C{x - w * 0.3},{y - h * 0.88} {x - w / 2},{y - h * 0.5} {x - w / 2},{y} L{x},{y} Z",
            "#000000", 'fill-opacity="0.18"')
        s.p(path([(x - w * 0.12, y), (x, y - h * 0.55), (x + w * 0.12, y)]), c["win"] if c["win"] else "#2a2222",
            "" if c["win"] else 'fill-opacity="0.55"')
        s.p(path([(x - w * 0.55, y + 1), (x + w * 0.55, y + 1), (x + w * 0.45, y + 4), (x - w * 0.45, y + 4)]), c["rub"][2])

    if c["win"]:
        s.circle(380, 900, 220, s.rgrad([(0, c["win"], 0.16), (0.5, c["win"], 0.05), (1, c["win"], 0)], 380, 900, 220))
    # windbreak wall
    for k in range(12):
        x = 196 + k * 13
        s.p(path([(x, 906), (x + 1, 896 - (k % 3) * 2), (x + 12, 895 - (k % 2) * 2), (x + 13, 906)]), c["rub"][1])
    # mess tent (a ridge tent)
    mx, my = 300, 908
    s.p(path([(mx - 50, my), (mx - 40, my - 40), (mx + 40, my - 40), (mx + 50, my)]), c["mess"])
    s.p(path([(mx - 40, my - 40), (mx + 40, my - 40), (mx + 26, my - 54), (mx - 26, my - 54)]), c["mess"])
    s.p(path([(mx + 10, my - 40), (mx + 40, my - 40), (mx + 50, my), (mx + 14, my)]), "#000000", 'fill-opacity="0.16"')
    if c["win"]:
        s.rect(mx - 30, my - 30, 22, 12, "#ffe7a8")
    for (x, y, w, ci) in [(400, 912, 56, 0), (462, 904, 46, 1), (520, 914, 58, 2), (580, 906, 44, 3), (232, 918, 50, 1),
                          (640, 916, 40, 0), (360, 932, 62, 3)]:
        tent(x, y, w, c["tents"][ci], True)
    # flag: Pakistan (green field, white band at the hoist, white crescent and star), flat rectangle
    fx, fy = 690, 922
    s.rect(fx - 1.5, fy - 150, 3, 150, "#2a2222" if mode != "night" else "#0a0a1e")
    fw, fh = 72, 48
    green = {"noon": "#0f6a34", "night": "#1a2e3a", "dawn": "#18603a"}[mode]
    white = {"noon": "#f4f2ea", "night": "#a8b0d8", "dawn": "#f0d8cc"}[mode]
    s.rect(fx + 1.5, fy - 150, fw * 0.25, fh, white)
    s.rect(fx + 1.5 + fw * 0.25, fy - 150, fw * 0.75, fh, green)
    cxm, cym = fx + 1.5 + fw * 0.62, fy - 150 + fh / 2
    s.circle(cxm, cym, fh * 0.28, white)
    s.circle(cxm + fh * 0.09, cym - fh * 0.05, fh * 0.24, green)
    sx_, sy_ = cxm + fh * 0.2, cym - fh * 0.12
    pts = []
    for k in range(10):
        r = fh * 0.1 if k % 2 == 0 else fh * 0.04
        a = -math.pi / 2 + k * math.pi / 5 + 0.5
        pts.append((sx_ + r * math.cos(a), sy_ + r * math.sin(a)))
    s.p(path(pts), white)
    # porters walking in from the right along the glacier with loads (shalwar kameez, pakol caps)
    if mode != "night":
        for (x, y, sc) in [(1020, 930, 1.0), (1068, 924, 0.95), (1120, 918, 0.9), (1172, 914, 0.86)]:
            s.add(f'<g transform="translate({x},{y}) scale({sc})">')
            s.p(path([(-11, 1), (13, 1), (10, 4), (-8, 4)]), c["rub"][2])  # eve c4: ground shadow seats the porter
            s.p(path([(-6, -34), (6, -34), (8, -12), (-8, -12)]), c["porter"][1])   # kameez
            s.rect(-6, -12, 5, 12, c["porter"][2])
            s.rect(1, -12, 5, 12, c["porter"][2])
            s.circle(0, -39, 4.5, c["porter"][3])
            s.p(path([(-5.5, -42), (5.5, -42), (5, -46), (-5, -46)]), c["porter"][0])    # pakol
            s.p(path([(4, -44), (20, -46), (22, -18), (6, -16)]), c["porter"][0])          # load on the back
            s.p(path([(13, -46), (22, -46), (22, -18), (14, -17)]), "#000000", 'fill-opacity="0.18"')
            s.add("</g>")
    # a far porter caravan coming up the middle moraine (small with distance; walkers + a pack mule), day only
    if mode != "night":
        def _on_mid(y):  # eve c4: the caravan walks on the middle belt's centre wherever the S-bend puts it
            for (xa, ya), (xb_, yb_) in zip(mid_cen, mid_cen[1:]):
                if ya <= y <= yb_:
                    return xa + (xb_ - xa) * (y - ya) / max(1e-6, yb_ - ya)
            return mid_cen[0][0]
        for i, (x, y) in enumerate([(_on_mid(yy), yy) for yy in (764, 752, 741, 731, 722)]):
            sc = 0.42 - i * 0.03
            s.add(f'<g transform="translate({x},{y}) scale({sc:.2f})">')
            if i == 2:   # the mule: body, legs, head, load
                s.p(path([(-18, -26), (14, -26), (16, -12), (-18, -12)]), c["porter"][2])
                for lx in (-16, -10, 8, 13):
                    s.rect(lx, -12, 3, 12, c["porter"][2])
                s.p(path([(14, -26), (24, -32), (27, -26), (17, -20)]), c["porter"][2])
                s.rect(-12, -36, 22, 10, c["porter"][0])
            else:
                s.p(path([(-6, -34), (6, -34), (8, -12), (-8, -12)]), c["porter"][1])
                s.rect(-6, -12, 5, 12, c["porter"][2])
                s.rect(1, -12, 5, 12, c["porter"][2])
                s.circle(0, -39, 4.5, c["porter"][3])
                s.p(path([(4, -44), (20, -46), (22, -18), (6, -16)]), c["porter"][0])
            s.add("</g>")
    # alpine choughs wheeling over the right wall (the only birds up here; bigger than true)
    bird = {"noon": "#1c1820", "night": "#0a0a1c", "dawn": "#1c1424"}[mode]
    for (bx, by, sc) in [(1230, 300, 1.0), (1290, 270, 0.8), (1180, 340, 0.7)]:
        s.p(f"M{bx - 14 * sc},{by - 3 * sc} Q{bx - 6 * sc},{by - 8 * sc} {bx},{by} Q{bx + 6 * sc},{by - 8 * sc} {bx + 14 * sc},{by - 4 * sc} "
            f"Q{bx + 6 * sc},{by - 4 * sc} {bx},{by + 3 * sc} Q{bx - 6 * sc},{by - 3 * sc} {bx - 14 * sc},{by - 3 * sc} Z", bird)
    # a cairn on the nearest hummock
    for (dx, dy, w) in [(0, 0, 26), (2, -10, 20), (0, -19, 14), (1, -26, 9)]:
        s.p(path([(1440 + dx - w / 2, 930 + dy), (1440 + dx - w * 0.4, 930 + dy - 9), (1440 + dx + w * 0.4, 930 + dy - 10),
                  (1440 + dx + w / 2, 930 + dy)]), c["rub"][2] if dy % 2 else c["rub"][1])
    return s.text()


if __name__ == "__main__":
    if "GA_OUT" not in os.environ:
        sys.exit("export GA_OUT=<night>/renders/f-golden-age first")
    t = render_all(build, "k2", "dawn")
    print("mean s", sum(t) / len(t))
