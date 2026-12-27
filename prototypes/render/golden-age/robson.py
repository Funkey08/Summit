"""Mount Robson from the visitor centre, as a golden-age travel poster.

Run: GA_OUT=<renders dir> nice uv run --with numpy --with pillow --with skia-python python robson.py
References: references/robson/notes.md; ref-1 (taken at the viewpoint: the broad south face, wider than tall, the
west skyline dropping steeply, a blunt snow-domed summit, a long level shoulder to the right, the face striped with
grey rock bands and snow on every ledge, darker triangular buttresses under the summit and the shoulder, a dark
spruce forest in front), ref-2 (the visitor centre's gabled timber building), ref-4 (evening light on the bands).

Cycle 12 rebuild: the skyline is hand-traced from ref-1 (`SKY`, ref-1 pixel coords mapped into the frame); the face
is drawn twice, once in lit and once in shade colours (the shade pass clipped to hand-shaped buttress facets), so
the bands run on through the shade without translucent overlays; the snow fraction of every band falls with depth
below the skyline (white summit pyramid, grey lower face striped with snow ledges), and the ledges thin out and
break by a smooth noise along each band, so no ledge floats as a separate dash.
"""
import math
import random
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from poster import (Svg, load_peak, ridge_pts, path, smooth_path, stars, render_all)

PEAK = load_peak("robson")

# ref-1 (960x542) skyline, traced by eye; summit (390,132) -> frame (860,245), scale 1.55
SKY_REF = [(60, 372), (122, 312), (160, 290), (200, 262), (240, 225), (275, 195), (300, 178), (320, 160),
           (350, 148), (378, 138), (390, 132), (405, 135), (430, 150), (470, 170), (510, 180), (540, 182),
           (580, 186), (620, 186), (640, 184), (655, 190), (670, 205), (685, 225), (700, 240), (720, 255),
           (760, 262), (800, 272), (850, 285), (900, 292)]
SX, SY, K = 860.0, 245.0, 1.55
SKY = [(SX + (rx - 390) * K, SY + (ry - 132) * K) for rx, ry in SKY_REF]
BASE = 712.0


def crest(x):
    for (xa, ya), (xb, yb) in zip(SKY, SKY[1:]):
        if xa <= x <= xb:
            return ya + (yb - ya) * (x - xa) / (xb - xa)
    return SKY[0][1] if x < SKY[0][0] else SKY[-1][1]


def ymap3(y):
    return 650 - (650 - y) * 0.5  # the valley walls pressed down so the face shows to the trees


PAL = {
    "noon": dict(
        sky=[(0, "#245aa6"), (0.6, "#6aa0d4"), (1, "#d2e2ec")],
        rock="#9296ac", rock_mid="#7c8098", rock_sh="#62677f", rock_sh2="#555a72", snow="#fbfbf6", snow_sh="#bcc8e0",
        wall="#2f4a42", wall_rock="#70748a", forest="#24382c", forest2="#16241c",
        meadow="#b0a25e", meadow2="#9a8c50", lawn="#8c8a4c", lawn2="#7c7642", river="#7ab4b4", river_hi="#a8d4d0",
        fireweed="#c0487a", rail="#6a4a32", rail_sh="#4a3222",
        hut="#8a5a3a", hut_roof="#4a3a36", win="#3a3030", moon=None),
    "night": dict(
        sky=[(0, "#070a28"), (0.6, "#1b1e58"), (1, "#3c3c7e")],
        rock="#464a82", rock_mid="#3a3e74", rock_sh="#2c2e60", rock_sh2="#262858", snow="#d4daf6", snow_sh="#8a92c8",
        wall="#1c2048", wall_rock="#34386c", forest="#0e1030", forest2="#080a22",
        meadow="#343a70", meadow2="#2c3266", lawn="#283062", lawn2="#232a58", river="#4a54a0", river_hi="#8a94d0",
        fireweed="#3a2a5a", rail="#24203e", rail_sh="#16142c",
        hut="#2a2448", hut_roof="#1a1636", win="#ffcf6a", moon=(1300, 120)),
    "dusk": dict(
        sky=[(0, "#2c3482"), (0.45, "#7c5ea2"), (0.8, "#eaa08a"), (1, "#f8cc90")],
        rock="#b07c88", rock_mid="#986a7e", rock_sh="#6e5276", rock_sh2="#62486c", snow="#ffd8c0", snow_sh="#a898cc",
        wall="#3a3a4e", wall_rock="#7a6278", forest="#262634", forest2="#181824",
        meadow="#6a6248", meadow2="#585238", lawn="#5a5440", lawn2="#4c4636", river="#6c5c98", river_hi="#b09ac8",
        fireweed="#a84a6a", rail="#4a3430", rail_sh="#322220",
        hut="#7a4a36", hut_roof="#3a2a30", win="#ffcf6a", moon=None),
}


def noise(x, seed):
    g = random.Random(seed)
    ph = [g.uniform(0, 6.28) for _ in range(3)]
    return (math.sin(x / 61.0 + ph[0]) * 0.5 + math.sin(x / 23.0 + ph[1]) * 0.3 + math.sin(x / 9.0 + ph[2]) * 0.2)


# aretes: the band lines lift a little where a rib stands out of the face (bedding seen in relief)
ARETES = [(SX + (rx - 390) * K) for rx in (300, 400, 470, 600, 700)]


def relief(x):
    return -sum(7.0 * math.exp(-((x - a) / 45.0) ** 2) for a in ARETES)


def bands():
    rb = random.Random(5)
    out = []
    y = SY - 30
    while y < BASE + 20:
        p = rb.uniform(15, 30)
        out.append((y, p, rb.randrange(1000)))
        y += p
    return out


TILT = 0.045  # the beds sink slightly to the right, parallel to the shoulder (ref-1)


def face(s, c, lit):
    rock, mid = (c["rock"], c["rock_mid"]) if lit else (c["rock_sh"], c["rock_sh2"])
    snow = c["snow"] if lit else c["snow_sh"]
    s.rect(-20, 0, 1640, 760, rock)
    xs = [x * 6.0 - 20 for x in range(275)]
    # c13: ledges were evenly ruled white stripes on every band; now each bed gets its own snow weight (some
    # none, some heavy), the noise swings wider so runs break into uneven lengths, and the darker beds fall
    # irregularly instead of every other band
    wr = random.Random(23)
    for j, (y0, p, seed) in enumerate(bands()):
        wsnow = wr.choice([0.0, 0.75, 1.0, 1.0, 1.25, 1.5])
        dark = wr.random() < 0.45
        dk = wr.uniform(0.4, 0.7)
        def ly(x):
            return y0 + TILT * (x - SX) + relief(x)
        top = [(x, ly(x)) for x in xs]
        if dark:
            s.p(path(top + [(x, y + p * dk) for x, y in top][::-1]), mid)
        # snow along the top of the band: its share falls with depth below the skyline, varies along the band by
        # a smooth noise and breaks where it runs out, so ledges start and end naturally
        run = []
        for x, y in top:
            d = y - crest(x)
            frac = 0.1 + 0.8 * math.exp(-max(0.0, d) / 95.0)
            near_cap = math.exp(-max(0.0, d) / 60.0)
            w = max(wsnow, near_cap)
            t = p * frac * w * (0.55 + 1.0 * noise(x, seed))
            if t > 3.4 and d > -4:
                run.append((x, y, t - 3.0))
            elif run:
                if len(run) > 5:
                    s.p(path([(x_, y_) for x_, y_, _ in run] + [(x_, y_ + t_) for x_, y_, t_ in run][::-1]), snow)
                run = []
        if len(run) > 5:
            s.p(path([(x_, y_) for x_, y_, _ in run] + [(x_, y_ + t_) for x_, y_, t_ in run][::-1]), snow)
    # the summit cap and the shoulder's ice: white from the skyline down a little (always snow-covered)
    cap = []
    x = SKY[0][0]
    rc = random.Random(17)
    while x <= SKY[-1][0]:
        k = math.exp(-((x - SX) / 170.0) ** 2)
        sh = 22 if SX + 180 < x < SX + 640 else 0
        cap.append((x, crest(x) + 8 + 34 * k + sh + rc.uniform(-4, 6)))
        x += rc.uniform(14, 30)
    s.p(path([(x_, crest(x_) - 6) for x_, _ in cap] + cap[::-1]), snow)


def buttress(rng, apex, left, right):
    """A shaded buttress face: from a notch on the skyline, its left edge falls steeply left and its right edge
    (the lit rib) falls nearly straight; edges are stepped a little where the beds cross them."""
    ax = apex
    ay = crest(ax) - 2

    def edge(pts):
        out = []
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            n = max(1, int((yb - ya) / 26))
            for i in range(n):
                t = i / n
                out.append((xa + (xb - xa) * t + rng.uniform(-5, 5), ya + (yb - ya) * t))
        out.append(pts[-1])
        return out
    L = edge([(ax, ay)] + left)
    R = edge([(ax, ay)] + right)
    return path(L + R[::-1])


def build(mode, W, H):
    c = PAL[mode]
    s = Svg(W, H)
    s.rect(0, 0, W, H, s.vgrad(c["sky"], 0, 700))
    if c["moon"]:
        moon = c["moon"]
        stars(s, random.Random(61), 260, 380, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70)
        s.circle(*moon, 120, s.rgrad([(0, "#c9c3ef", 0.35), (1, "#c9c3ef", 0)], *moon, 120))
        s.circle(*moon, 42, "#fbf3d6")

    # ---- the massif: hand-traced from ref-1
    md = path(SKY + [(1640, SKY[-1][1]), (1640, 760), (-20, 760), (-20, SKY[0][1])])
    mc = s.clip(md)
    s.add(f'<g clip-path="url(#{mc})">')
    face(s, c, True)
    # buttress shade faces (light from the right): under the summit, under the shoulder's end, the west wing
    rg = random.Random(12)
    fac = " ".join([
        buttress(rg, SX - 6, [(SX - 70, 400), (SX - 120, 560), (SX - 150, 760)],
                 [(SX + 14, 330), (SX + 30, 470), (SX + 10, 760)]),
        buttress(rg, SX + (510 - 390) * K, [(SX + 150, 420), (SX + 110, 560), (SX + 90, 760)],
                 [(SX + 200, 400), (SX + 228, 540), (SX + 220, 760)]),
        buttress(rg, SX + (655 - 390) * K, [(SX + 380, 430), (SX + 350, 560), (SX + 330, 760)],
                 [(SX + 420, 440), (SX + 450, 560), (SX + 470, 760)]),
        buttress(rg, SX + (240 - 390) * K, [(SX - 270, 460), (SX - 320, 600), (SX - 350, 760)],
                 [(SX - 225, 450), (SX - 215, 600), (SX - 230, 760)]),
    ])
    fc = s.clip(fac)
    s.add(f'<g clip-path="url(#{fc})">')
    face(s, c, False)
    s.add("</g>")
    s.add("</g>")

    # ---- the valley walls (layer 3, pressed down): forested, grey rock above the trees
    wl = ridge_pts(PEAK["layers"][3]["ridge"], ymap3, tol=2.0)
    wd = path(wl + [(1620, H + 10), (-20, H + 10)])
    s.p(wd, c["wall"])
    wc = s.clip(wd)
    s.add(f'<g clip-path="url(#{wc})">')
    wl_d = [(i * 4.0, ymap3(PEAK["layers"][3]["ridge"][i])) for i in range(401)]
    s.p(path(wl_d + [(x, y + 52) for x, y in wl_d][::-1]), c["wall_rock"])
    # the treeline: spruce and fir spires climbing into the grey rock, taller and denser low, thinning high
    rt_ = random.Random(23)
    x = -10.0
    while x < 1620:
        i = max(0, min(400, int(x / 4)))
        yb = wl_d[i][1] + 52 + rt_.uniform(-4, 6)
        h = rt_.uniform(8, 26) * (1.6 if rt_.random() < 0.15 else 1.0)
        w = h * rt_.uniform(0.26, 0.34)
        s.p(path([(x - w, yb + 6), (x, yb - h), (x + w, yb + 6)]), c["wall"])
        x += rt_.uniform(5, 13)
    s.add("</g>")

    # ---- forest band: spruce and fir spires of varied height on one crown line
    rf = random.Random(9)
    FY = 704.0
    s.rect(-20, FY - 6, W + 40, H - FY + 20, c["forest2"])
    x = -10.0
    while x < 1620:
        h = rf.uniform(40, 110)
        w = h * rf.uniform(0.22, 0.3)
        s.p(path([(x - w, FY + 4), (x, FY - h), (x + w, FY + 4)]), c["forest"] if rf.random() < 0.6 else c["forest2"])
        x += rf.uniform(10, 26)
    # the CN mainline along the forest foot (~1 km out) with a long freight: double-stack wells ~6 m (about 9 px),
    # the locomotive 22 m (about 30 px) at the head, heading west (left); a pale ballast line under it
    TY = 711.0
    s.rect(360, TY, 760, 2.2, {"noon": "#8c8670", "night": "#3a3e6e", "dusk": "#6a5e58"}[mode])
    cars = {"noon": ["#8a4a36", "#4a5a6e", "#6a6a4a", "#7a3a30", "#3e4a5a"],
            "night": ["#1c1c3e", "#20224a", "#1a1a38"],
            "dusk": ["#5a3a3a", "#3e3a52", "#4e4640"]}[mode]
    rtr = random.Random(83)
    x = 420.0
    loco = {"noon": "#b8402e", "night": "#262448", "dusk": "#7a3a34"}[mode]
    s.p(path([(x, TY), (x, TY - 8.5), (x + 4, TY - 10.5), (x + 30, TY - 10.5), (x + 30, TY)]), loco)
    if mode == "night":
        s.circle(x + 1, TY - 7, 2.2, "#ffe7a6")
    x += 32
    while x < 1060:
        ln = 25.0
        s.rect(x, TY - 9.5 * rtr.uniform(0.9, 1.0), ln, 9.5, cars[rtr.randrange(len(cars))])
        x += ln + 1.6
    # the meadow (late-summer tawny grass) and the mown visitor-centre lawn nearer
    s.p(smooth_path([(-20, 714), (400, 712), (900, 715), (1300, 712), (1620, 714)], close=False)
        + f" L1620,{H + 10} L-20,{H + 10} Z", c["meadow"])
    s.p(smooth_path([(-20, 760), (500, 754), (1000, 764), (1620, 758)], close=False)
        + f" L1620,{H + 10} L-20,{H + 10} Z", c["meadow2"])
    s.p(smooth_path([(-20, 846), (600, 836), (1100, 848), (1620, 840)], close=False)
        + f" L1620,{H + 10} L-20,{H + 10} Z", c["lawn"])
    s.p(smooth_path([(-20, 950), (700, 940), (1200, 952), (1620, 944)], close=False)
        + f" L1620,{H + 10} L-20,{H + 10} Z", c["lawn2"])
    # the Robson River: milky glacier water coming out of the forest, narrow far and widening near
    rt = [(1130, 711), (1150, 722), (1200, 742), (1240, 768), (1250, 800), (1225, 846), (1230, 900), (1290, 960),
          (1360, H + 10)]
    rbm = [(1520, H + 10), (1420, 955), (1350, 896), (1330, 846), (1350, 798), (1318, 762), (1250, 736), (1166, 711)]
    s.p(smooth_path(rt + rbm, close=True), c["river"])
    hl = [(1170, 716), (1222, 742), (1262, 770), (1272, 800), (1252, 846), (1262, 900), (1322, 958), (1390, H + 10),
          (1420, H + 10), (1346, 956), (1290, 898), (1284, 846), (1300, 800), (1284, 766), (1240, 740), (1182, 716)]
    s.p(smooth_path(hl, close=True), c["river_hi"])
    # (c12: willow clumps along the banks were tried and dropped: they read as loaves and overlapped the water)
    # fireweed drifts on the meadow, ~60-120 m out: 1.2 m plants about 18-30 px tall at that distance
    rfw = random.Random(31)
    for (dx0, dy0, n) in [(560, 744, 9), (760, 752, 12), (960, 740, 7), (1450, 748, 8)]:
        for _ in range(n):
            x = dx0 + rfw.uniform(-70, 70)
            y = dy0 + rfw.uniform(-3, 6)
            h = (y - 700) * 0.6 * rfw.uniform(0.8, 1.15)
            s.p(path([(x - 1.0, y), (x - 1.0, y - h * 0.45), (x + 1.0, y - h * 0.45), (x + 1.0, y)]), c["meadow2"])
            s.p(smooth_path([(x - h * 0.1, y - h * 0.4), (x - h * 0.09, y - h * 0.75), (x, y - h),
                             (x + h * 0.09, y - h * 0.75), (x + h * 0.1, y - h * 0.4)]), c["fireweed"])
    # the visitor centre (ref-2), ~150 m out: 6 m to the ridge (about 56 px), 22 m long (about 200 px)
    hx, hy = 250.0, 722.0
    s.p(path([(hx - 96, hy), (hx - 96, hy - 26), (hx + 96, hy - 26), (hx + 96, hy)]), c["hut"])
    s.p(path([(hx - 108, hy - 24), (hx - 50, hy - 58), (hx + 50, hy - 58), (hx + 108, hy - 24)]), c["hut_roof"])
    for k in range(6):
        s.rect(hx - 78 + k * 28, hy - 20, 11, 10, c["win"])
    # the split-rail fence along the lawn's edge, ~15-25 m out: a 1.2 m fence is (y - 700) * 0.75 px tall
    def gy(x):
        return 868 - x * 0.07
    posts = [-20 + 128 * k for k in range(6)]
    for rail in (0.42, 0.82):
        pts_top, pts_bot = [], []
        for x in (-20, posts[-1]):
            hgt = (gy(x) - 700) * 0.75
            pts_top.append((x, gy(x) - hgt * rail))
            pts_bot.append((x, gy(x) - hgt * rail + hgt * 0.08))
        s.p(path(pts_top + pts_bot[::-1]), c["rail"])
    for x in posts:
        hgt = (gy(x) - 700) * 0.75
        w = hgt * 0.07
        s.p(path([(x - w, gy(x)), (x - w, gy(x) - hgt), (x + w, gy(x) - hgt * 1.03), (x + w, gy(x))]), c["rail_sh"])
    # (c12: a near fireweed clump in the bottom-left corner was tried and dropped: spindly stems and twig leaves)
    return s.text()


if __name__ == "__main__":
    t = render_all(build, "robson", "dusk")
    print("mean s", sum(t) / len(t))
