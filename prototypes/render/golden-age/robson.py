"""Mount Robson from the visitor centre, as a golden-age travel poster (DRAFT in cycle 8: render with GA_OUT only).

Run: GA_OUT=<scratch dir> nice uv run --with numpy --with pillow --with skia-python python robson.py
References: references/robson/notes.md; ref-1 (the broad south face, wider than tall: the west skyline dropping
steeply, a blunt snow-domed summit, a long level shoulder to the right; the face striped with tilted grey rock bands
and snow on every ledge; a cap cloud streaming east; a dark spruce forest with pale aspen trunks in front), ref-2
(the visitor centre's gabled timber building).
"""
import math
import random
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from poster import (Svg, load_peak, ridge_pts, path, smooth_path, stars, render_all, cloud_mass, dp)

PEAK = load_peak("robson")


def ymap2(y):
    return 700 - (700 - y) * 1.22  # c8 draft: the face raised 1.22x about the valley floor (it read small)


def ymap3(y):
    return 650 - (650 - y) * 0.5  # the valley walls pressed down so the face shows to the trees


PAL = {
    "noon": dict(
        sky=[(0, "#245aa6"), (0.6, "#6aa0d4"), (1, "#d2e2ec")],
        rock="#8a8ea6", rock_mid="#7a7e98", rock_sh="#62667e", snow="#fbfbf6", snow_sh="#b6c2de", wall="#3e5a48", wall_sh="#2c4234",
        wall_rock="#7c7e8e", forest="#24382c", forest2="#16241c", aspen="#e6e2d4", meadow="#a8a05a", meadow2="#8e8a4a", river="#6a9ac0", river_hi="#9cc2dc", fireweed="#c0487a",
        hut="#8a5a3a", hut_roof="#4a3a36", win="#3a3030", cloud="#fcfbf6", cloud_sh="#cad4e6", moon=None),
    "night": dict(
        sky=[(0, "#070a28"), (0.6, "#1b1e58"), (1, "#3c3c7e")],
        rock="#3e4278", rock_mid="#363a6e", rock_sh="#2c2e60", snow="#d4daf6", snow_sh="#8a92c8", wall="#1c2048", wall_sh="#14163a",
        wall_rock="#34386c", forest="#0e1030", forest2="#080a22", aspen="#5a5e90", meadow="#1e2248", meadow2="#181c40", river="#2c3270", river_hi="#5a62a0", fireweed="#3a2a5a",
        hut="#2a2448", hut_roof="#1a1636", win="#ffcf6a", cloud="#a4aadc", cloud_sh="#6c72ae", moon=(1300, 120)),
    "dusk": dict(
        sky=[(0, "#2c3482"), (0.45, "#7c5ea2"), (0.8, "#eaa08a"), (1, "#f8cc90")],
        rock="#a8788a", rock_mid="#946a80", rock_sh="#6e5276", snow="#ffd8c0", snow_sh="#a898cc", wall="#3a3a4e", wall_sh="#2a2a3e",
        wall_rock="#7a6278", forest="#262634", forest2="#181824", aspen="#d8b090", meadow="#6a6248", meadow2="#585238", river="#b08aa6", river_hi="#e8b4a4", fireweed="#a84a6a",
        hut="#7a4a36", hut_roof="#3a2a30", win="#ffcf6a", cloud="#ffd8b8", cloud_sh="#c890a6", moon=None),
}


def build(mode, W, H):
    c = PAL[mode]
    s = Svg(W, H)
    s.rect(0, 0, W, H, s.vgrad(c["sky"], 0, 640))
    if c["moon"]:
        moon = c["moon"]
        stars(s, random.Random(61), 260, 380, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70)
        s.circle(*moon, 120, s.rgrad([(0, "#c9c3ef", 0.35), (1, "#c9c3ef", 0)], *moon, 120))
        s.circle(*moon, 42, "#fbf3d6")

    # ---- the massif (layer 2)
    pts = ridge_pts(PEAK["layers"][2]["ridge"], ymap2, tol=1.5)
    dense = [(i * 4.0, ymap2(PEAK["layers"][2]["ridge"][i])) for i in range(401)]

    def crest(x):
        i = max(0, min(399, int(x / 4)))
        (xa, ya), (xb, yb) = dense[i], dense[i + 1]
        return ya + (yb - ya) * (x - xa) / 4.0
    sx, sy = min(pts, key=lambda p: p[1])
    md = path(pts + [(1620, 700), (-20, 700)])
    s.p(md, c["rock"])
    mc = s.clip(md)
    s.add(f'<g clip-path="url(#{mc})">')
    # big facets (light from the right/south-east): the west face left of the summit rib in shade, two buttress
    # shade faces under the shoulder
    # (c9: the big shade faces are drawn after the strata, translucent, so the bedding runs on through the shade)
    def shade_faces():
        op = 'fill-opacity="0.62"'
        s.p(path([(sx - 2, sy), (sx - 60, sy + 120), (sx - 150, sy + 260), (sx - 230, 700), (-20, 700), (-20, 300)]),
            c["rock_sh"], op)
        for (x0, x1, x2) in [(sx + 150, sx + 110, sx + 60), (sx + 380, sx + 330, sx + 250)]:
            y0 = crest(x0)
            s.p(path([(x0, y0 + 4), (x1, y0 + 140), (x2, 700), (x2 - 70, 700), (x1 - 40, y0 + 160), (x0 - 12, y0 + 10)]),
                c["rock_sh"], op)
    # c9 strata (cycle-8 fault: the short ledge strips read as floating white dashes): continuous tilted rock bands
    # in a second grey across the whole face, all dipping one way at one angle (bedding), uneven thickness and
    # spacing; snow lies only as a thin strip along the top of every second or third band, broken where a gully
    # crosses it -- long ledges that start and end at gullies, never free-floating dashes
    rb = random.Random(5)
    TILT = 0.1
    gullies = sorted([sx - 170, sx + 40, sx + 290, sx + 560])
    y = sy + 46
    j = 0
    while y < 690:
        th = rb.uniform(12, 30)

        def ly(x, yy=y):
            return yy + (sx - x) * TILT
        s.p(path([(-20, ly(-20)), (1620, ly(1620)), (1620, ly(1620) + th), (-20, ly(-20) + th)]), c["rock_mid"])
        if j % 3 != 1:  # snow on this ledge, in long runs between gullies
            for ga, gb in zip([-20] + gullies, gullies + [1620]):
                if rb.random() < 0.72:
                    a, b = ga + rb.uniform(8, 22), gb - rb.uniform(8, 22)
                    if b - a < 50:
                        continue
                    sth = rb.uniform(7, 13)
                    lo = []
                    n = max(2, int((b - a) / 30))
                    for k in range(n + 1):
                        xx = b - (b - a) * k / n
                        lo.append((xx, ly(xx) + sth * (0.6 + 0.4 * math.sin(math.pi * k / n)) + rb.uniform(-1, 1.5)))
                    s.p(path([(a, ly(a) - 1), (b, ly(b) - 1)] + lo), c["snow"])
        y += th + rb.uniform(18, 44)
        j += 1
    # gullies: a few shade clefts cut down through the strata at uneven gaps, each its own width and length,
    # narrow at the top and widening to a blunt foot
    rg = random.Random(12)
    for gx in gullies:
        g0 = crest(gx) + 30
        wf = rg.uniform(14, 40)
        foot = g0 + (700 - g0) * rg.choice([1.0, 1.0, 0.7])
        dx = (foot - g0) * 0.05
        s.p(path([(gx - 3, g0), (gx + 4, g0), (gx + wf * 0.5 - dx, foot), (gx - wf * 0.5 - dx, foot)]), c["rock_sh"])
    shade_faces()
    # summit ice cap and the snowed shoulder (white all year)
    cap = []
    x = -20.0
    while x <= 1620:
        k = math.exp(-((x - sx) / 230.0) ** 2)
        d = 14 + 46 * k + (14 if sx < x < sx + 480 else 0) + rb.uniform(-6, 8)
        cap.append((x, crest(x) + d))
        x += rb.uniform(18, 40)
    s.p(path([(x_, crest(x_) - 10) for x_, _ in cap] + cap[::-1]), c["snow"])
    # (c9: the flat summit shade wedge and the cap cloud above the summit were dropped: a pasted plane and a
    # floating lens)
    s.add("</g>")

    # ---- the valley walls (layer 3, pressed down): forested, grey rock above the trees
    wl = ridge_pts(PEAK["layers"][3]["ridge"], ymap3, tol=2.0)
    wd = path(wl + [(1620, H + 10), (-20, H + 10)])
    s.p(wd, c["wall"])
    wc = s.clip(wd)
    s.add(f'<g clip-path="url(#{wc})">')
    wl_d = [(i * 4.0, ymap3(PEAK["layers"][3]["ridge"][i])) for i in range(401)]
    rock_top = [(x, y) for x, y in wl_d]
    s.p(path(rock_top + [(x, y + 40 + 25 * math.sin(x / 70.0)) for x, y in rock_top][::-1]), c["wall_rock"])
    s.add("</g>")

    # ---- forest band: spruce and fir spires of varied height on one crown line, pale aspen trunks at its edge
    rf = random.Random(9)
    FY = 690.0
    s.rect(-20, FY - 6, W + 40, H - FY + 20, c["forest2"])
    x = -10.0
    while x < 1620:
        h = rf.uniform(40, 110)
        w = h * rf.uniform(0.22, 0.3)
        s.p(path([(x - w, FY + 4), (x, FY - h), (x + w, FY + 4)]), c["forest"] if rf.random() < 0.6 else c["forest2"])
        x += rf.uniform(10, 26)
    # (c9: the aspens were dropped: their pale crowns read as arrows)
    # meadow and the visitor-centre lawn: late-summer tawny grass, the Robson River winding across it, fireweed
    s.p(smooth_path([(-20, 730), (400, 724), (900, 732), (1300, 726), (1620, 730)], close=False)
        + f" L1620,{H + 10} L-20,{H + 10} Z", c["meadow"])
    s.p(smooth_path([(-20, 800), (500, 794), (1000, 804), (1620, 798)], close=False)
        + f" L1620,{H + 10} L-20,{H + 10} Z", c["meadow2"])
    river_top = [(-20, 760), (300, 772), (620, 790), (900, 812), (1120, 846), (1300, 900), (1420, 960), (1500, H + 10)]
    river_bot = [(1600, H + 10), (1480, 950), (1340, 884), (1150, 832), (920, 798), (640, 780), (320, 764), (-20, 750)]
    s.p(smooth_path(river_top + river_bot, close=True), c["river"])
    s.p(smooth_path([(-20, 754), (320, 767), (640, 784), (920, 804), (1150, 838), (1330, 890), (1450, 955),
                     (1530, H + 10), (1500, H + 10), (1400, 950), (1290, 892), (1120, 840), (900, 806), (620, 786),
                     (300, 768), (-20, 757)], close=True), c["river_hi"])
    rfw = random.Random(31)
    for (dx0, dy0, n) in [(140, 940, 9), (330, 980, 12), (520, 930, 7), (90, 1010, 6)]:  # fireweed drifts
        s.p(smooth_path([(dx0 - 90, dy0 + 6), (dx0 - 50, dy0 - 12), (dx0 + 30, dy0 - 16), (dx0 + 90, dy0 + 6)]),
            c["meadow2"])
        for _ in range(n):
            x = dx0 + rfw.uniform(-70, 70)
            y = dy0 + rfw.uniform(-4, 8)
            h = (24 + (y - 900) * 0.3) * rfw.uniform(0.8, 1.15)
            s.p(path([(x - 1.4, y), (x - 1.4, y - h * 0.45), (x + 1.4, y - h * 0.45), (x + 1.4, y)]), c["meadow2"])
            s.p(smooth_path([(x - h * 0.1, y - h * 0.4), (x - h * 0.09, y - h * 0.75), (x, y - h),
                             (x + h * 0.09, y - h * 0.75), (x + h * 0.1, y - h * 0.4)]), c["fireweed"])
    # the visitor centre (ref-2): a low gabled timber building on the left, 6 m to the ridge (about 1/3 of the near
    # spruce heights)
    hx, hy = 230.0, 800.0
    s.p(path([(hx - 90, hy), (hx - 90, hy - 34), (hx + 90, hy - 34), (hx + 90, hy)]), c["hut"])
    s.p(path([(hx - 104, hy - 32), (hx - 40, hy - 76), (hx + 40, hy - 76), (hx + 104, hy - 32)]), c["hut_roof"])
    for k in range(5):
        s.rect(hx - 70 + k * 30, hy - 26, 14, 14, c["win"])
    return s.text()


if __name__ == "__main__":
    if "GA_OUT" not in os.environ:
        sys.exit("robson.py is a draft: render with GA_OUT=<scratch dir>")
    t = render_all(build, "robson", "dusk")
    print("mean s", sum(t) / len(t))
