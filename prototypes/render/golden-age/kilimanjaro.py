"""Kilimanjaro (Kibo) from Moshi, as a golden-age travel poster.

Run: nice uv run --with numpy --with pillow --with skia-python python kilimanjaro.py
"""
import math
import random
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from poster import (Svg, load_peak, ridge_pts, path, smooth_path, stars, render_all)

PEAK = load_peak("kilimanjaro")
HZ = PEAK["projection"]["horizonY"]


def ymap(y):
    return 720 + (y - HZ) * 1.35


PAL = {
    "noon": dict(
        sky=[(0, "#2a5ca6"), (0.55, "#6b9ccf"), (1, "#d7e4e6")],
        lit="#6f6fa6", shade="#55578e", ice="#fbf9f2", ice_shade="#c9d2ea", rim="#ffffff",
        cloud="#fffaf0", cloud_under="#cfd3e6", forest="#2f4038", forest2="#263530",
        plain="#d6b46a", plain2="#c29a52", road="#b9572f", road2="#9a4426",
        wall="#f1e9d8", roof=["#b5452a", "#8a4a36", "#9aa0a2", "#c46a3a"], win=None,
        tree="#3d4e34", tree2="#2e3d29", acacia="#2a2e22", banana="#4f7a3a", banana2="#3b5f2c", light="left"),
    "night": dict(
        sky=[(0, "#080a28"), (0.6, "#1d1f5a"), (1, "#3c3a7c")],
        lit="#3b3d80", shade="#2c2e6c", ice="#dfe5fa", ice_shade="#9aa4d6", rim="#eef1ff",
        cloud="#555a9a", cloud_under="#33366e", forest="#121430", forest2="#0e1028",
        plain="#24224a", plain2="#1c1b40", road="#3a2440", road2="#2c1c38",
        wall="#2c2c58", roof=["#1a1a3a", "#20183a", "#1c1c40", "#221a3c"], win="#ffcf6a",
        tree="#141634", tree2="#0e0f2a", acacia="#07081c", banana="#131636", banana2="#0d0f2a", light="right"),
    "dawn": dict(
        sky=[(0, "#2c3480"), (0.5, "#8a6aa4"), (0.85, "#eea08c"), (1, "#f8c88a")],
        lit="#a27290", shade="#5a5790", ice="#ffdcc6", ice_shade="#a8a6d6", rim="#fff0e0",
        cloud="#ffd8b8", cloud_under="#c58ba6", forest="#2e2e50", forest2="#25264a",
        plain="#c98a5a", plain2="#a86a48", road="#b04a30", road2="#8a3a2a",
        wall="#f0d2b8", roof=["#a8402a", "#7a3a30", "#8a7a8a", "#b8603a"], win="#ffd27a",
        tree="#3a3448", tree2="#2c283c", acacia="#1c1a2c", banana="#3e4a3a", banana2="#2e382c", light="right"),
}


def build(mode, W, H):
    c = PAL[mode]
    s = Svg(W, H)
    s.rect(0, 0, W, H, s.vgrad(c["sky"], 0, 720))
    if mode == "night":
        moon = (330, 170)
        stars(s, random.Random(13), 240, 560, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70)
        s.circle(*moon, 120, s.rgrad([(0, "#c9c3ef", 0.35), (1, "#c9c3ef", 0)], *moon, 120))
        s.circle(*moon, 44, "#fbf3d6")

    # ---- Kibo: the true ridge, simplified; a flat-topped dome, never a point
    ridge = [max(v, 302.0) for v in PEAK["layers"][2]["ridge"]]  # the crater rim reads as a level crest, never a point
    pts = ridge_pts(ridge, ymap, tol=2.0)
    sx = 1035.0
    sy = min(y for _, y in pts)
    dome = smooth_path(pts, close=False) + " L1600,760 L0,760 Z"
    dc = s.clip(dome)
    s.add(f'<g clip-path="url(#{dc})">')
    s.p(dome, c["lit"] if c["light"] == "left" else c["shade"])
    # the face toward the light: one big facet split along a gentle fall line
    if c["light"] == "left":
        s.p(path([(sx + 40, sy - 20), (sx + 160, 760), (1610, 760), (1610, sy - 20)]), c["shade"])
    else:
        s.p(path([(sx - 30, sy - 20), (sx + 90, 760), (1610, 760), (1610, sy - 20)]), c["lit"])
    # southern icefields: separate white tongues running down-left from the rim, plus a thin rim line
    tongues = [(-150, 0, 14, 120, 0.9), (-95, 0, 18, 150, 0.85), (-30, 0, 22, 170, 0.8), (35, 0, 16, 120, 0.75),
               (95, 0, 12, 90, 0.7), (-200, 0, 8, 60, 0.95), (140, 0, 9, 60, 0.7)]
    for dx, _, w, ln, ang in tongues:
        x0 = sx + dx
        i = min(400, max(0, int(round(x0 / 4))))
        y0 = ymap(ridge[i]) - 4
        x1, y1 = x0 - ln * math.sin(ang) * 0.9, y0 + ln * math.cos(ang) * 0.75
        tip = [(x0 - w, y0), (x0 + w, y0), (x0 + w * 0.6 - ln * 0.25, y0 + ln * 0.35), (x1 + 2, y1), (x1 - 4, y1 - 6),
               (x0 - w * 0.9 - ln * 0.3, y0 + ln * 0.3)]
        s.p(path(tip), c["ice"] if (c["light"] == "left" or dx > -30) else c["ice_shade"])
    rim = [(x, y) for x, y in pts if abs(x - sx) < 200]
    s.p(smooth_path([(x, y - 3) for x, y in rim], close=False) + " " + " ".join(f"L{x:.1f},{y + 4:.1f}" for x, y in rim[::-1]) + " Z", c["rim"])
    s.add("</g>")

    # ---- forest and farm belt: the long dark ramp below the clouds (drawn first; the belt's base sits on it)
    belt_y = ymap(560)
    s.p(path([(-10, belt_y + 30), (600, belt_y + 34), (1600, belt_y + 28), (1610, 760), (-10, 760)]), c["forest"])
    s.p(path([(-10, belt_y + 95)] + [(x, belt_y + 92 + 5 * math.sin(x / 21.0)) for x in range(0, 1601, 20)] + [(1610, 790), (-10, 790)]), c["forest2"])

    # ---- the cloud belt on the forest zone (2,500-3,000 m): one long band with lumpy tops, Kibo floats above it
    rng = random.Random(5)
    lumps = []
    x = -40
    while x < 1680:
        r = rng.uniform(16, 58) * (1.15 if 700 < x < 1300 else 1.0)
        lumps.append((x, belt_y - r * rng.uniform(0.1, 0.6), r))
        x += r * rng.uniform(0.8, 1.3)
    cl = s.clip(f"M-30,0 H1660 V{belt_y + 38} H-30 Z")
    s.add(f'<g clip-path="url(#{cl})">')
    for (x, y, r) in lumps:
        s.circle(x + 8, y + 26, r, c["cloud_under"])
    s.rect(-20, belt_y + 4, 1660, 40, c["cloud_under"])
    for (x, y, r) in lumps:
        s.circle(x, y, r, c["cloud"])
    s.rect(-20, belt_y - 4, 1660, 18, c["cloud"])
    s.add("</g>")
    # the belt's flat, slightly ragged base
    s.p(path([(-20, belt_y + 34)] + [(x, belt_y + 46 + 6 * math.sin(x / 37.0) + 3 * math.sin(x / 11.0)) for x in range(0, 1641, 20)] + [(1640, belt_y + 34)]), c["cloud_under"])

    # ---- dry-season plains with the red laterite road, and Moshi under its shade trees
    s.p(path([(-10, 735), (1610, 728), (1610, H + 10), (-10, H + 10)]), c["plain"])
    s.p(smooth_path([(-10, 820), (500, 805), (1000, 790), (1610, 780)], close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["plain2"])
    hr = random.Random(8)
    # far town band: one continuous scalloped band of shade-tree crowns, roofs in front
    crowns = [(-10, 760)] + [(x, 742 + 5 * math.sin(x / 7.3) + 4 * math.sin(x / 23.0)) for x in range(0, 1601, 8)] + [(1610, 760), (1610, 790), (-10, 790)]
    s.p(path(crowns), c["tree2"])
    for i in range(70):
        x = hr.uniform(0, 1600)
        y = hr.uniform(745, 785)
        w, h = hr.uniform(10, 22), hr.uniform(6, 10)
        s.rect(x, y - h, w, h, c["wall"])
        s.p(path([(x - 2, y - h), (x + w + 2, y - h), (x + w, y - h - 4), (x, y - h - 4)]), hr.choice(c["roof"]))
        if c["win"] and hr.random() < 0.7:
            s.rect(x + 2.5, y - h + 1.5, 4, 4, c["win"])
            if w > 14:
                s.rect(x + w - 7, y - h + 1.5, 4, 4, c["win"])
    for i in range(26):
        x = hr.uniform(0, 1600)
        y = hr.uniform(780, 800)
        r = hr.uniform(14, 22)
        for dx, dy, k in [(-r * 0.7, 2, 0.75), (r * 0.7, 3, 0.7), (0, -r * 0.35, 1.0)]:
            s.circle(x + dx, y - 12 + dy, r * k, c["tree"])
    # dry field strips on the plain (flat, few, ruled like a lithograph's colour plates)
    for (x0, y0, x1, y1, w) in [(-10, 870, 300, 850, 40), (700, 900, 1500, 860, 34), (1000, 960, 1610, 925, 50), (-10, 960, 200, 945, 30)]:
        s.p(path([(x0, y0), (x1, y1), (x1, y1 + w * 0.5), (x0, y0 + w * 0.5)]), c["plain2"])
    # the road sweeping in from the bottom-left corner
    s.p(f"M330,{H + 10} C450,960 640,880 980,800 L1004,802 C700,885 560,960 520,{H + 10} Z", c["road"])
    s.p(f"M420,{H + 10} C520,965 680,885 990,801 L1004,802 C700,885 560,960 520,{H + 10} Z", c["road2"])
    # a mid-distance umbrella thorn on the plain (one metre scale: ~60% of the near tree)
    mx, my = 1190, 870
    s.p(smooth_path([(mx - 90, my + 3), (mx, my - 5), (mx + 95, my + 3)], close=False) + " Z", c["plain2"])
    s.p(f"M{mx - 5},{my} C{mx - 4},{my - 40} {mx - 8},{my - 70} {mx - 18},{my - 98} L{mx - 10},{my - 100} C{mx + 3},{my - 70} {mx + 5},{my - 40} {mx + 6},{my} Z", c["acacia"])
    s.p(f"M{mx + 2},{my - 50} C{mx + 14},{my - 70} {mx + 30},{my - 86} {mx + 44},{my - 96} L{mx + 47},{my - 92} C{mx + 30},{my - 78} {mx + 14},{my - 60} {mx + 5},{my - 40} Z", c["acacia"])
    for (cx, cy, rx, ry) in [(mx, my - 98, 105, 13), (mx + 10, my - 110, 70, 11)]:
        s.p(smooth_path([(cx - rx, cy + ry * 0.4), (cx - rx * 0.5, cy - ry * 0.8), (cx, cy - ry), (cx + rx * 0.55, cy - ry * 0.8), (cx + rx, cy + ry * 0.3)], close=False)
            + f" L{cx + rx * 0.7:.1f},{cy + ry * 0.6:.1f} L{cx - rx * 0.7:.1f},{cy + ry * 0.6:.1f} Z", c["acacia"])

    # ---- umbrella thorn acacia framing the left: flat layered crown on a forked trunk
    a = c["acacia"]
    s.p(f"M190,{H + 10} C200,900 205,780 170,640 L186,636 C222,760 222,880 226,{H + 10} Z", a)
    s.p("M196,760 C240,700 300,640 360,600 L366,610 C310,650 252,712 206,780 Z", a)
    s.p("M184,700 C150,660 110,620 60,590 L52,600 C100,630 140,670 176,716 Z", a)
    for (cx, cy, rx, ry) in [(220, 610, 250, 30), (330, 590, 150, 26), (100, 588, 140, 24), (235, 568, 160, 24), (190, 548, 90, 18)]:
        rr = random.Random(int(cx + cy))
        top = [(cx - rx, cy + ry * 0.35)]
        n = 9
        for k in range(1, n):
            t = k / n
            hump = math.sin(math.pi * t) ** 0.6
            top.append((cx - rx + 2 * rx * t, cy - ry * hump * rr.uniform(0.7, 1.05)))
        top.append((cx + rx, cy + ry * 0.3))
        s.p(smooth_path(top, close=False) + f" L{cx + rx * 0.7:.1f},{cy + ry * 0.5:.1f} L{cx - rx * 0.7:.1f},{cy + ry * 0.55:.1f} Z", a)

    # ---- banana leaves in the bottom-right corner (Chagga home gardens)
    for (bx, by, ang, ln, col) in [(1600, 1000, -2.4, 330, "banana"), (1560, 1030, -2.0, 300, "banana2"),
                                   (1500, 1040, -1.75, 260, "banana"), (1610, 900, -2.8, 260, "banana2")]:
        dx, dy = math.cos(ang), math.sin(ang)
        nx, ny = -dy, dx
        tx, ty = bx + dx * ln, by + dy * ln
        wv = ln * 0.16
        d = (f"M{bx},{by} Q{bx + dx * ln * 0.5 + nx * wv * 1.6:.1f},{by + dy * ln * 0.5 + ny * wv * 1.6:.1f} {tx:.1f},{ty:.1f} "
             f"Q{bx + dx * ln * 0.5 - nx * wv * 1.2:.1f},{by + dy * ln * 0.5 - ny * wv * 1.2:.1f} {bx},{by} Z")
        s.p(d, c[col])
        s.add(f'<path d="M{bx},{by} L{tx:.1f},{ty:.1f}" stroke="{c["banana2"] if col == "banana" else c["banana"]}" stroke-width="3" fill="none"/>')
    return s.text()


if __name__ == "__main__":
    t = render_all(build, "kilimanjaro", "dawn")
    print("mean s", sum(t) / len(t))
