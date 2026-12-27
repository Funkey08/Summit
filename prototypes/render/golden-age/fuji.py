"""Mt. Fuji from the north shore of Lake Kawaguchi, as a golden-age travel poster.

Run: nice uv run --with numpy --with pillow --with skia-python python fuji.py
"""
import math
import random
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from poster import (Svg, load_peak, ridge_pts, path, smooth_path, blob, mirror, stars, render_all)

PEAK = load_peak("fuji")
HZ = PEAK["projection"]["horizonY"]


def ymap(y):
    return 700 + (y - HZ) * 1.15


PAL = {
    "noon": dict(
        sky=[(0, "#2c5fa8"), (0.45, "#6fa3d3"), (0.8, "#cfe0e6"), (1, "#f4e8cc")],
        lit="#8a90c8", mid="#6a6fb0", shade="#4c5092", forest="#2e4466", forest2="#253a58",
        snow_lit="#fdfaf1", snow_mid="#e2e8f4", snow_shade="#b9c5e2", gully="#aebbdc",
        cloud="#fffbf2", cloud_under="#cdd2ea", shore="#2a4648", shore2="#3a5a52", wall="#efe7d4", roof="#3a4a6a",
        win=None, lake=[(0, "#3c78b8"), (1, "#1e4f8c")], lake_tint="#1f4f8a", lake_a=0.48, streak="#9cc3e6",
        bank="#c9a35c", bank2="#a27c3e", bank3="#7f5a2a", grass="#dcc79a", plume="#f2ead6",
        leaf=["#e8602a", "#d23a1f", "#f39b3b", "#9a2616"], trunk="#3c2a22", light="left"),
    "night": dict(
        sky=[(0, "#090c2c"), (0.5, "#1c1f58"), (0.85, "#36367a"), (1, "#4b4588")],
        lit="#3f4388", mid="#2f3274", shade="#23255c", forest="#181b44", forest2="#13163a",
        snow_lit="#dfe5fa", snow_mid="#aeb8e2", snow_shade="#7c86c0", gully="#8992c8",
        cloud="#5c609e", cloud_under="#353874", shore="#0e1030", shore2="#14173a", wall="#2a2a55", roof="#0b0c26",
        win="#ffcf6a", lake=[(0, "#1a1f55"), (1, "#0b0e30")], lake_tint="#0b0e30", lake_a=0.5, streak="#f3e3ae",
        bank="#1c1a3e", bank2="#16143a", bank3="#100e2c", grass="#2c2a58", plume="#8f8cc0",
        leaf=["#3a1838", "#2c1230", "#4d2244", "#1e0c24"], trunk="#120a1c", light="left"),
    "dusk": dict(
        sky=[(0, "#2e3584"), (0.4, "#7a5d9e"), (0.72, "#e08f8f"), (1, "#f8c483")],
        lit="#9a6f9e", mid="#725e9c", shade="#4e4a88", forest="#33355f", forest2="#2a2c52",
        snow_lit="#ffd8c8", snow_mid="#f2bccb", snow_shade="#a6a6d8", gully="#c99fbe",
        cloud="#ffd9b8", cloud_under="#c58ba6", shore="#2b2a52", shore2="#3a3462", wall="#e9c9b4", roof="#2f2c58",
        win="#ffd27a", lake=[(0, "#7d6aa6"), (1, "#3b3d80")], lake_tint="#3a3c7e", lake_a=0.45, streak="#ffd6a8",
        bank="#a8654a", bank2="#7f4a3e", bank3="#5a3236", grass="#c48a62", plume="#f6d9b8",
        leaf=["#e4502a", "#c4301e", "#f28a36", "#7e1e1a"], trunk="#2e1d22", light="right"),
}


def build(mode, W, H):
    c = PAL[mode]
    rng = random.Random(7)
    s = Svg(W, H)
    WATER = 708.0

    # ---- sky (smooth gradient, as on Broders' PLM skies)
    s.rect(0, 0, W, WATER + 2, s.vgrad(c["sky"], 0, WATER))
    if mode == "night":
        moon = (300, 165)
        stars(s, random.Random(11), 230, 560, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70)
        s.circle(*moon, 120, s.rgrad([(0, "#c9c3ef", 0.35), (1, "#c9c3ef", 0)], *moon, 120))
        s.circle(*moon, 46, "#fbf3d6")
    if mode == "dusk":
        # a low, warm band of sun-lit cloud strips (flat, crisp-edged)
        for (x, y, w) in [(120, 520, 320), (980, 470, 260), (1180, 560, 380), (60, 600, 240)]:
            s.p(smooth_path([(x, y), (x + w * 0.3, y - 10), (x + w, y - 3), (x + w * 0.95, y + 7), (x + 10, y + 8)]),
                "#f6b48c", 'fill-opacity="0.85"')

    mark = s.mark()
    # ---- Fuji: the true ridge from the DEM, simplified into a few straight facets
    ridge = PEAK["layers"][2]["ridge"]
    pts = ridge_pts(ridge, ymap, tol=3.0)
    sy = min(y for _, y in pts)
    sx = 800.0
    cone = path(pts + [(1600, WATER + 6), (0, WATER + 6)])
    cid = s.clip(cone)
    s.add(f'<g clip-path="url(#{cid})">')
    s.p(cone, c["mid"])
    left_face = path([(sx - 30, sy - 5), (540, WATER + 10), (-10, WATER + 10), (-10, sy - 5)])
    right_face = path([(sx + 25, sy - 5), (930, WATER + 10), (1610, WATER + 10), (1610, sy - 5)])
    s.p(left_face, c["lit"] if c["light"] == "left" else c["shade"])
    s.p(right_face, c["shade"] if c["light"] == "left" else c["lit"])
    # forest skirt: a dark band with a gently scalloped tree-line
    fl = [(x, 628 + 7 * math.sin(x / 37.0) + 5 * math.sin(x / 13.0 + 1)) for x in range(-20, 1640, 20)]
    s.p(path(fl + [(1620, WATER + 10), (-20, WATER + 10)]), c["forest"])
    fl2 = [(x, 668 + 5 * math.sin(x / 29.0 + 2)) for x in range(-20, 1640, 20)]
    s.p(path(fl2 + [(1620, WATER + 10), (-20, WATER + 10)]), c["forest2"])
    # snow cap with ragged fingers that follow the radial gullies
    # one snow line (same altitude), broken by long fingers down the radial gullies
    edge = []
    r2 = random.Random(4)
    x = 1180.0
    while x >= 420:
        base = 440 + 9 * math.sin(x / 41.0) + 5 * math.sin(x / 17.0 + 2)
        edge.append((x, base))
        gap = r2.uniform(18, 44)
        fw = r2.uniform(3, 7)
        depth = r2.uniform(30, 125) * max(0.25, 1 - abs(x - sx) / 600)
        fx = x - gap / 2
        lean = (fx - sx) * 0.16 * depth / 100
        edge += [(fx + fw, base + 4), (fx + fw * 0.4 + lean * 0.5, base + depth * 0.55),
                 (fx + lean, base + depth), (fx - fw * 0.5 + lean * 0.5, base + depth * 0.5), (fx - fw, base + 4)]
        x -= gap
    snow = path([(1200, -10)] + edge + [(400, -10)])
    # detached streaks lower down the gullies (the frayed lower edge)
    streaks = ""
    for i in range(26):
        gx = r2.uniform(470, 1130)
        if abs(gx - sx) > 330:
            continue
        gy = 470 + r2.uniform(0, 70) * (1 - abs(gx - sx) / 400)
        ln = r2.uniform(14, 40)
        lean = (gx - sx) * 0.16 * ln / 100
        streaks += path([(gx - 1.6, gy), (gx + 1.6, gy), (gx + lean, gy + ln)]) + " "
    snow_all = snow + " " + streaks
    s.p(snow_all, c["snow_mid"])
    sl = s.clip(left_face)
    sr = s.clip(right_face)
    s.add(f'<g clip-path="url(#{sl})"><path d="{snow_all}" fill="{c["snow_lit"] if c["light"] == "left" else c["snow_shade"]}"/></g>')
    s.add(f'<g clip-path="url(#{sr})"><path d="{snow_all}" fill="{c["snow_shade"] if c["light"] == "left" else c["snow_lit"]}"/></g>')
    # gully shadows: thin radial wedges from the crater rim
    snowclip = s.clip(snow)
    s.add(f'<g clip-path="url(#{snowclip})">')
    for ang, ln in [(-0.62, 160), (-0.45, 120), (-0.25, 190), (0.05, 150), (0.22, 175), (0.4, 120), (0.58, 150)]:
        x0 = sx + 60 * math.sin(ang)
        y0 = sy + 8
        x1, y1 = x0 + ln * math.sin(ang) * 1.3, y0 + ln
        s.p(path([(x0 - 1.2, y0), (x1, y1), (x0 + 1.8, y0)]), c["gully"], 'fill-opacity="0.8"')
    s.add("</g>")
    s.add("</g>")

    # ---- flank cumulus at 2,000-3,000 m (separate puffs, not a belt)
    def cloud(cx, cy, w, hgt):
        # flat-bottomed cumulus: a scalloped top, a crisp lavender underside band
        top = [(cx - w / 2, cy)]
        nb = 5
        for i in range(nb):
            t = (i + 0.5) / nb
            bx = cx - w / 2 + t * w
            hh = hgt * (1 - abs(t - 0.42) * 1.5) + 6
            top.append((bx - w / nb * 0.45, cy - hh * 0.75))
            top.append((bx, cy - hh))
            top.append((bx + w / nb * 0.45, cy - hh * 0.75))
        top.append((cx + w / 2, cy))
        d = smooth_path(top + [(cx + w * 0.42, cy + 12), (cx - w * 0.42, cy + 12)])
        s.p(d, c["cloud"])
        uc = s.clip(d)
        s.add(f'<g clip-path="url(#{uc})"><rect x="{cx - w}" y="{cy - 4}" width="{2 * w}" height="40" fill="{c["cloud_under"]}"/></g>')
    cloud(585, 548, 230, 46)
    cloud(1075, 580, 150, 30)

    # ---- far shore of Kodachi / Funatsu: dark wooded strip, small houses, hotels to the east (left)
    shore = ridge_pts(PEAK["layers"][3]["ridge"], ymap, tol=2.0)
    shore = [(x, min(max(y, WATER - 30 + 0.6 * (y - 657)), WATER - 8)) for x, y in shore]
    s.p(path(shore + [(1600, WATER + 2), (0, WATER + 2)]), c["shore2"])
    s.p(path([(0, WATER - 9)] + [(x, WATER - 9 + 2 * math.sin(x / 9)) for x in range(0, 1601, 16)] + [(1600, WATER + 2), (0, WATER + 2)]),
        c["shore"])
    hr = random.Random(5)
    x = 30
    while x < 1580:
        if 700 < x < 900:
            x += 40
            continue
        hotel = x < 480 and hr.random() < 0.35
        w = hr.uniform(14, 22) if hotel else hr.uniform(7, 11)
        h = hr.uniform(16, 24) if hotel else hr.uniform(5, 7)
        y0 = WATER - 2 - h
        s.rect(x, y0, w, h, c["wall"])
        s.p(path([(x - 1, y0), (x + w / 2, y0 - (2 if hotel else 3.5)), (x + w + 1, y0)]), c["roof"])
        if c["win"]:
            rows = int(h // 5)
            for r_ in range(rows):
                for q in range(int(w // 5)):
                    if hr.random() < 0.45:
                        s.rect(x + 1.5 + q * 5, y0 + 2 + r_ * 5, 2.2, 2.2, c["win"])
        x += w + hr.uniform(4, 26)

    # ---- lake with the mirrored mountain
    s.rect(0, WATER, W, 900 - WATER, s.vgrad(c["lake"], WATER, 900))
    mirror(s, mark, WATER, c["lake_tint"], c["lake_a"])
    # a few flat ripple bars, crisp, poster-style
    rr = random.Random(9)
    for i in range(22):
        y = WATER + 12 + (i ** 1.35) * 2.6
        x0 = rr.uniform(0, 1500)
        w = rr.uniform(40, 220) * (1 + i / 20)
        s.rect(x0, y, w, 1.4 + i * 0.08, c["streak"], 'fill-opacity="0.35"')
    if mode == "night":
        for i in range(16):  # moon glint path
            y = WATER + 10 + i * 9.5
            w = 60 - i * 1.5 + rr.uniform(-12, 12)
            s.rect(300 - w / 2 + rr.uniform(-8, 8), y, w, 2.4, c["streak"], 'fill-opacity="0.75"')
        # lit hotel windows trembling in the water
        for i in range(10):
            xw = rr.uniform(40, 460)
            s.rect(xw, WATER + 6 + rr.uniform(0, 30), rr.uniform(3, 7), 1.5, c["win"], 'fill-opacity="0.6"')

    # ---- near bank (Oishi Park): diagonal rising to the right, flat ochre masses
    bank = [(-10, 905), (300, 890), (700, 872), (1100, 850), (1400, 832), (1610, 818), (1610, H + 10), (-10, H + 10)]
    s.p(smooth_path(bank[:6], close=False).replace("Z", "") + f" L1610,{H + 10} L-10,{H + 10} Z", c["bank"])
    band = [(-10, 945), (400, 935), (800, 912), (1200, 890), (1610, 872)]
    s.p(smooth_path(band, close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["bank2"])
    band2 = [(-10, 990), (500, 982), (1000, 960), (1610, 935)]
    s.p(smooth_path(band2, close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["bank3"])
    # shore line where bank meets water
    s.p(smooth_path([(-10, 902), (300, 887), (700, 869), (1100, 847), (1400, 829), (1610, 815)], close=False)
        + " L1610,818 L1400,832 L1100,850 L700,872 L300,890 L-10,905 Z", c["streak"], f'fill-opacity="{0.25 if mode == "night" else 0.5}"')

    # silver grass (susuki) clumps: thin curved blades and plumes
    def susuki(bx, by, n, hgt, seed):
        g = random.Random(seed)
        for _ in range(n):
            a = g.uniform(-0.5, 0.6)
            h = hgt * g.uniform(0.7, 1.1)
            tx, ty = bx + math.sin(a) * h, by - math.cos(a) * h
            cx_, cy_ = bx + math.sin(a) * h * 0.3, by - h * 0.6
            s.add(f'<path d="M{bx + g.uniform(-8, 8):.1f},{by} Q{cx_:.1f},{cy_:.1f} {tx:.1f},{ty:.1f}" stroke="{c["grass"]}" stroke-width="2.2" fill="none" stroke-linecap="round"/>')
            # plume: a drooping teardrop
            px, py = tx + 10 * math.sin(a + 0.6), ty + 6
            s.p(smooth_path([(tx, ty), (px + 4, py - 8), (px + 10, py + 10), (px - 2, py + 4)]), c["plume"])
    susuki(120, 960, 14, 140, 1)
    susuki(330, 935, 9, 95, 2)
    susuki(980, 905, 8, 80, 3)

    # ---- stone lantern (night: lit) on the bank
    lx, ly = 470, 925
    stone = "#2a2850" if mode == "night" else ("#6e5a52" if mode == "dusk" else "#8f8a7a")
    stone2 = "#1c1a3c" if mode == "night" else ("#4f3f40" if mode == "dusk" else "#6c6758")
    if mode == "night":
        s.circle(lx, ly - 70, 90, s.rgrad([(0, "#ffc56a", 0.45), (1, "#ffc56a", 0)], lx, ly - 70, 90))
    s.rect(lx - 26, ly - 6, 52, 10, stone2)
    s.rect(lx - 7, ly - 52, 14, 48, stone)
    s.rect(lx - 22, ly - 60, 44, 9, stone2)
    s.rect(lx - 17, ly - 92, 34, 32, stone)
    s.rect(lx - 9, ly - 85, 18, 18, "#ffcf6a" if mode == "night" else ("#ffcf8a" if mode == "dusk" else stone2))
    s.p(path([(lx - 34, ly - 92), (lx, ly - 116), (lx + 34, ly - 92), (lx + 26, ly - 98), (lx - 26, ly - 98)]), stone2)
    s.circle(lx, ly - 119, 5, stone2)

    # ---- Japanese maple framing the right edge (deciduous, never evergreen here)
    L = c["leaf"]
    tr = [(1395, H + 10), (1405, 880), (1385, 700), (1335, 520), (1300, 390)]
    s.p(smooth_path(tr, close=False) + " L1340,385 L1370,520 L1425,700 L1440,880 L1450,{0} Z".format(H + 10), c["trunk"])
    for (x0, y0, x1, y1, w) in [(1320, 440, 1190, 300, 7), (1330, 470, 1480, 300, 8)]:
        s.add(f'<path d="M{x0},{y0} Q{(x0 + x1) / 2},{y1 + 20} {x1},{y1}" stroke="{c["trunk"]}" stroke-width="{w}" fill="none" stroke-linecap="round"/>')
    br = random.Random(21)

    def lobed(cx, cy, rx, ry, lobes, amp, phase):
        pts = []
        n = lobes * 4
        for k in range(n):
            a = 2 * math.pi * k / n + phase
            r = 1 + amp * (0.5 + 0.5 * math.cos(lobes * (a - phase))) - amp * 0.5
            pts.append((cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)))
        return smooth_path(pts)
    masses = [(1440, 150, 230, 125, 7), (1230, 270, 150, 80, 6), (1520, 360, 150, 85, 6), (1560, 20, 170, 110, 6),
              (1350, 395, 120, 62, 5)]
    lxs = -1 if c["light"] == "left" else 1
    for (cx, cy, rx, ry, lb) in masses:
        s.p(lobed(cx, cy + 12, rx, ry, lb, 0.16, 0.3), L[3])
    for (cx, cy, rx, ry, lb) in masses:
        d = lobed(cx, cy, rx * 0.97, ry * 0.92, lb, 0.16, 0.3)
        s.p(d, L[1])
        cc = s.clip(d)
        s.add(f'<g clip-path="url(#{cc})"><path d="{lobed(cx + lxs * rx * 0.28, cy - ry * 0.32, rx * 0.85, ry * 0.7, lb, 0.18, 0.9)}" fill="{L[0]}"/>'
              f'<path d="{lobed(cx + lxs * rx * 0.5, cy - ry * 0.55, rx * 0.45, ry * 0.4, lb - 2, 0.2, 1.4)}" fill="{L[2]}"/></g>')
    # a few falling leaves (small flat diamonds) over the water
    for i in range(0):
        fx, fy = br.uniform(1050, 1560), br.uniform(450, 820)
        s.p(path([(fx, fy - 5), (fx + 5, fy), (fx, fy + 5), (fx - 5, fy)]), L[0] if mode != "night" else L[2])
    if mode == "night":
        # moonlit rim on the canopy's left edges
        for (cx, cy, rx, ry, lb) in masses:
            s.p(lobed(cx - rx * 0.62, cy - ry * 0.1, rx * 0.22, ry * 0.5, 4, 0.15, 0.2), "#6a3a66", 'fill-opacity="0.8"')
    return s.text()


if __name__ == "__main__":
    t = render_all(build, "fuji", "dusk")
    print("mean s", sum(t) / len(t))
