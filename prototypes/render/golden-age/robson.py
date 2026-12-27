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
        rock="#8a8ea6", rock_sh="#62667e", snow="#fbfbf6", snow_sh="#b6c2de", wall="#3e5a48", wall_sh="#2c4234",
        wall_rock="#7c7e8e", forest="#24382c", forest2="#16241c", aspen="#e6e2d4", meadow="#8a9a4c", meadow2="#74843e",
        hut="#8a5a3a", hut_roof="#4a3a36", win="#3a3030", cloud="#fcfbf6", cloud_sh="#cad4e6", moon=None),
    "night": dict(
        sky=[(0, "#070a28"), (0.6, "#1b1e58"), (1, "#3c3c7e")],
        rock="#3e4278", rock_sh="#2c2e60", snow="#d4daf6", snow_sh="#8a92c8", wall="#1c2048", wall_sh="#14163a",
        wall_rock="#34386c", forest="#0e1030", forest2="#080a22", aspen="#5a5e90", meadow="#1e2248", meadow2="#181c40",
        hut="#2a2448", hut_roof="#1a1636", win="#ffcf6a", cloud="#a4aadc", cloud_sh="#6c72ae", moon=(1300, 120)),
    "dusk": dict(
        sky=[(0, "#2c3482"), (0.45, "#7c5ea2"), (0.8, "#eaa08a"), (1, "#f8cc90")],
        rock="#a8788a", rock_sh="#6e5276", snow="#ffd8c0", snow_sh="#a898cc", wall="#3a3a4e", wall_sh="#2a2a3e",
        wall_rock="#7a6278", forest="#262634", forest2="#181824", aspen="#d8b090", meadow="#6a6248", meadow2="#585238",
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
    s.p(path([(sx - 2, sy), (sx - 60, sy + 120), (sx - 150, sy + 260), (sx - 230, 700), (-20, 700), (-20, 300)]),
        c["rock_sh"])
    for (x0, x1, x2) in [(sx + 150, sx + 110, sx + 60), (sx + 380, sx + 330, sx + 250)]:
        y0 = crest(x0)
        s.p(path([(x0, y0 + 4), (x1, y0 + 140), (x2, 700), (x2 - 70, 700), (x1 - 40, y0 + 160), (x0 - 12, y0 + 10)]),
            c["rock_sh"])
    # tilted ledge bands: snow lying on the strata (ref-1), long broken strips dipping gently to the left, spacing
    # and thickness uneven, each strip shaded where it crosses a shade face (drawn twice: snow, then snow shade
    # clipped to the shade faces)
    rb = random.Random(5)
    bands = []
    y = sy + 30
    while y < 660:
        th = rb.uniform(5, 16) * (1.3 if y < sy + 160 else 1.0)
        tilt = rb.uniform(0.06, 0.13)
        x = -20.0
        while x < 1620:
            ln = rb.uniform(60, 240)
            if rb.random() < 0.8:
                a, b = x, x + ln
                ya, yb = y + (sx - a) * tilt, y + (sx - b) * tilt
                # a ledge: crisp top edge, the lower edge ragged where snow spills down the step below
                lo = []
                n = max(2, int(ln / 26))
                for k in range(n + 1):
                    u = k / n
                    xx = b - (b - a) * u
                    lo.append((xx, ya + (yb - ya) * (1 - u) + th * rb.uniform(0.5, 1.3) * math.sin(math.pi * u) ** 0.5))
                bands.append([(a, ya), (b, yb)] + lo)
            x += ln + rb.uniform(16, 90)
        y += rb.uniform(16, 40)
    for b in bands:
        s.p(path(b), c["snow"])
    # summit ice cap and the snowed shoulder (white all year)
    cap = []
    x = -20.0
    while x <= 1620:
        k = math.exp(-((x - sx) / 230.0) ** 2)
        d = 14 + 46 * k + (14 if sx < x < sx + 480 else 0) + rb.uniform(-6, 8)
        cap.append((x, crest(x) + d))
        x += rb.uniform(18, 40)
    s.p(path([(x_, crest(x_) - 10) for x_, _ in cap] + cap[::-1]), c["snow"])
    s.p(path([(sx - 2, sy), (sx - 40, sy + 70), (sx - 90, sy + 120), (sx - 140, crest(sx - 140) + 30),
              (sx - 140, sy - 20)]), c["snow_sh"])
    s.add("</g>")
    if mode != "night":
        # the cap cloud streaming east from the summit (ref-1)
        cloud_mass(s, sx + 200, sy + 6, 300, 20, 4, c["cloud"], c["cloud_sh"], light=1, aspect=3.2)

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
    x = 30.0
    while x < 1600:
        if rf.random() < 0.45:  # aspen: a pale trunk standing on the forest floor with a small bare crown
            th = rf.uniform(36, 60)
            s.rect(x, FY + 2 - th, 3.2, th, c["aspen"])
            s.p(path([(x - 7, FY - th + 14), (x + 1.6, FY - th - 6), (x + 10, FY - th + 14)]), c["aspen"])
        x += rf.uniform(30, 90)
    # meadow and the visitor-centre lawn
    s.p(smooth_path([(-20, 730), (400, 724), (900, 732), (1300, 726), (1620, 730)], close=False)
        + f" L1620,{H + 10} L-20,{H + 10} Z", c["meadow"])
    s.p(smooth_path([(-20, 800), (500, 794), (1000, 804), (1620, 798)], close=False)
        + f" L1620,{H + 10} L-20,{H + 10} Z", c["meadow2"])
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
