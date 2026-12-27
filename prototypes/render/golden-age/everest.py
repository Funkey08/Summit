"""Mount Everest from Kala Patthar, as a golden-age travel poster.

Run: nice uv run --with numpy --with pillow --with skia-python python everest.py
"""
import math
import random
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from poster import (Svg, load_peak, ridge_pts, path, smooth_path, stars, render_all)

PEAK = load_peak("everest")
HZ = PEAK["projection"]["horizonY"]


def ymap(y):
    return 700 + (y - HZ) * 1.12


PAL = {
    "noon": dict(
        sky=[(0, "#0f2a78"), (0.55, "#2f5cae"), (1, "#8fb3dc")],
        far="#e9eef8", far_shade="#aab8dc", far_rock="#7d8aa8",
        pyr="#3a3550", pyr_shade="#2a2640", band="#c9b07a", plume="#f4f6fb",
        near="#f7f8fb", near_shade="#b4c2e2", near_rock="#7a7f96",
        sea="#f4f2ec", sea_under="#c8cfe4", crest="#4a4038", crest2="#352d28", crest_lit="#6e5f50",
        flags=["#2f62c4", "#f4f2ea", "#d23a2a", "#3e9a50", "#f2c230"], string="#3a3030", light="right"),
    "night": dict(
        sky=[(0, "#060822"), (0.6, "#16184e"), (1, "#2f2f6e")],
        far="#a7b0e0", far_shade="#5c64a6", far_rock="#3c4280",
        pyr="#1a1a40", pyr_shade="#121232", band="#4a4670", plume="#9aa2d8",
        near="#c4cbf0", near_shade="#5a62a4", near_rock="#30356e",
        sea="#4a4f92", sea_under="#2e3270", crest="#0d0d24", crest2="#08081a", crest_lit="#1c1c3c",
        flags=["#24306a", "#5a5e94", "#4a2a50", "#244a50", "#5a5230"], string="#05050f", light="left"),
    "dusk": dict(
        sky=[(0, "#26307a"), (0.5, "#6c5aa0"), (0.85, "#e09a8c"), (1, "#f2be8c")],
        far="#ffd2b0", far_shade="#9c8cc0", far_rock="#8a6a8a",
        pyr="#8a4a48", pyr_shade="#5a3448", band="#f2b878", plume="#ffe0c8",
        near="#ffc8a8", near_shade="#8f80bc", near_rock="#7a5a7a",
        sea="#e8b8b0", sea_under="#9a86b8", crest="#2a2236", crest2="#1c1828", crest_lit="#4a3a48",
        flags=["#3a5ab0", "#f2e6d8", "#c8402e", "#3e8a58", "#f0b83a"], string="#1c1420", light="left"),
}


def facets(s, pts, base, col, light, lean=0.28):
    """Shade one side of every crest: from each local peak a fall line runs down to the base; the side away
    from the light gets the shadow colour. Big clean facets, as on the posters."""
    n = len(pts)
    for i in range(1, n - 1):
        x, y = pts[i]
        if y < pts[i - 1][1] and y < pts[i + 1][1]:
            # walk to the neighbouring low point on the shadow side
            step = -1 if light == "right" else 1
            j = i
            while 0 < j < n - 1 and pts[j + step][1] > pts[j][1]:
                j += step
            seg = pts[min(i, j): max(i, j) + 1]
            fx = x + (base - y) * lean * (1 if light == "right" else -1)
            lx = pts[j][0] + (base - pts[j][1]) * lean * (1 if light == "right" else -1)
            poly = seg + [(fx, base), (lx, base)] if step == 1 else seg + [(fx, base), (lx, base)]
            s.p(path(poly), col)


def build(mode, W, H):
    c = PAL[mode]
    s = Svg(W, H)
    s.rect(0, 0, W, H, s.vgrad(c["sky"], 0, 640))
    if mode == "night":
        moon = (250, 130)
        stars(s, random.Random(14), 300, 520, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70)
        s.circle(*moon, 120, s.rgrad([(0, "#c9c3ef", 0.35), (1, "#c9c3ef", 0)], *moon, 120))
        s.circle(*moon, 42, "#fbf3d6")

    base = 760
    # ---- far range (layer 2): Changtse, Lho La, Everest's black summit pyramid
    far = ridge_pts(PEAK["layers"][2]["ridge"], ymap, tol=3.0)
    fd = path(far + [(1600, base), (0, base)])
    fc = s.clip(fd)
    s.add(f'<g clip-path="url(#{fc})">')
    s.p(fd, c["far"])
    facets(s, far, base, c["far_shade"], c["light"])
    sx, sy = min(far, key=lambda p: p[1])
    # the black pyramid: dark rock with snow only on its ledges, and the Yellow Band
    pyr = path([(sx - 2, sy - 4), (sx - 230, sy + 330), (sx - 120, sy + 300), (sx - 40, sy + 330), (sx + 60, sy + 290), (sx + 170, sy + 330), (sx + 260, sy + 330), (sx + 4, sy - 4)])
    s.p(pyr, c["pyr"])
    pc = s.clip(pyr)
    s.add(f'<g clip-path="url(#{pc})">')
    s.p(path([(sx + 2, sy - 4), (sx + 110, sy + 340), (sx + 300, sy + 340), (sx + 300, sy - 4)] if c["light"] == "left" else
             [(sx + 2, sy - 4), (sx - 60, sy + 340), (sx - 300, sy + 340), (sx - 300, sy - 4)]), c["pyr_shade"])
    s.p(path([(sx - 100, sy + 88), (sx + 120, sy + 66), (sx + 120, sy + 80), (sx - 100, sy + 102)]), c["band"])
    rr = random.Random(2)
    for k in range(9):
        y = sy + 20 + k * 18
        x0 = sx - 60 + rr.uniform(-30, 30)
        w = rr.uniform(20, 60)
        s.p(path([(x0, y), (x0 + w, y - w * 0.12), (x0 + w - 6, y - w * 0.12 + 3), (x0 + 4, y + 3)]), c["far"])
    s.add("</g>")
    s.add("</g>")
    # the summit plume, blowing to the left (east)
    pl = smooth_path([(sx + 2, sy + 6), (sx - 30, sy + 2), (sx - 110, sy + 6), (sx - 210, sy + 22), (sx - 150, sy + 34), (sx - 70, sy + 40), (sx - 20, sy + 44), (sx - 8, sy + 26)])
    s.p(pl, c["plume"], 'fill-opacity="0.92"')

    # ---- near range (layer 3): the West Shoulder and Nuptse's great fluted wall
    near = ridge_pts(PEAK["layers"][3]["ridge"], ymap, tol=3.0)
    nd = path(near + [(1600, base + 40), (0, base + 40)])
    nc = s.clip(nd)
    s.add(f'<g clip-path="url(#{nc})">')
    s.p(nd, c["near"])
    facets(s, near, base + 40, c["near_shade"], c["light"], lean=0.22)
    # ice flutes and rock ribs on Nuptse: thin dark wedges down from the crest
    rr = random.Random(4)
    for k in range(9):
        i = rr.randint(220, 400)
        x = i * 4.0
        y = ymap(PEAK["layers"][3]["ridge"][i]) + rr.uniform(10, 40)
        ln = rr.uniform(90, 200)
        w = rr.uniform(8, 18)
        s.p(path([(x - 1, y), (x + 2, y), (x + w - ln * 0.12, y + ln), (x - w * 0.6 - ln * 0.12, y + ln * 0.8)]), c["near_shade"])
    for k in range(5):
        i = rr.randint(80, 210)
        x = i * 4.0
        y = ymap(PEAK["layers"][3]["ridge"][i]) + rr.uniform(10, 40)
        ln = rr.uniform(60, 130)
        w = rr.uniform(6, 12)
        s.p(path([(x - 1, y), (x + 2, y), (x + w + ln * 0.1, y + ln), (x - w * 0.6 + ln * 0.1, y + ln * 0.8)]), c["near_shade"])
    s.add("</g>")

    # ---- a sea of cloud filling the Khumbu valley
    rng = random.Random(6)
    sea_y = 700
    lumps = []
    x = -40
    while x < 1680:
        r = rng.uniform(14, 44)
        lumps.append((x, sea_y - r * rng.uniform(0.1, 0.5), r))
        x += r * rng.uniform(0.9, 1.4)
    cl = s.clip(f"M-30,0 H1660 V{sea_y + 30} H-30 Z")
    s.add(f'<g clip-path="url(#{cl})">')
    for (x, y, r) in lumps:
        s.circle(x + 6, y + 16, r, c["sea_under"])
    for (x, y, r) in lumps:
        s.circle(x, y, r, c["sea"])
    s.add("</g>")
    s.rect(-20, sea_y, 1660, H - sea_y + 20, c["sea"])
    s.p(path([(-20, sea_y + 26)] + [(x, sea_y + 30 + 4 * math.sin(x / 29.0)) for x in range(0, 1641, 20)] + [(1640, H + 10), (-20, H + 10)]), c["sea_under"])

    # ---- Kala Patthar's crest of broken blocks, diagonal up to the right, with the cairn and prayer flags
    crest_pts = [(-10, 900), (120, 880), (210, 872), (260, 850), (330, 846), (380, 830), (470, 826), (520, 800),
                 (600, 790), (660, 770), (760, 760), (840, 744), (900, 748), (980, 722), (1060, 716), (1100, 700),
                 (1180, 696), (1240, 680), (1320, 676), (1400, 690), (1470, 712), (1540, 730), (1610, 740)]
    s.p(path(crest_pts + [(1610, H + 10), (-10, H + 10)]), c["crest"])
    cc = s.clip(path(crest_pts + [(1610, H + 10), (-10, H + 10)]))
    s.add(f'<g clip-path="url(#{cc})">')
    # lit block tops facing the light, and a darker lower slab
    rb = random.Random(9)
    for k in range(len(crest_pts) - 1):
        (x0, y0), (x1, y1) = crest_pts[k], crest_pts[k + 1]
        d = rb.uniform(18, 40)
        s.p(path([(x0, y0), (x1, y1), (x1 - 8, y1 + d), (x0 + 6, y0 + d * 0.8)]), c["crest_lit"])
    s.p(path([(-10, 980), (500, 930), (1000, 860), (1610, 820), (1610, H + 10), (-10, H + 10)]), c["crest2"])
    s.add("</g>")
    # cairn
    cx, cy = 1250, 680
    for (dx, dy, w, h) in [(-34, 0, 70, 22), (-26, -20, 54, 22), (-18, -38, 38, 20), (-10, -54, 22, 18)]:
        s.p(path([(cx + dx, cy + dy), (cx + dx + w, cy + dy), (cx + dx + w - 4, cy + dy - h), (cx + dx + 4, cy + dy - h)]), c["crest_lit"])
    s.add(f'<path d="M{cx},{cy - 72} L{cx},{cy - 140}" stroke="{c["string"]}" stroke-width="4"/>')

    # prayer-flag strings: catenaries from the pole down to rocks, small flat flags in the five colours
    def string(x0, y0, x1, y1, sag, nflags, seed):
        g = random.Random(seed)
        pts_ = []
        for k in range(nflags + 1):
            t = k / nflags
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t + sag * 4 * t * (1 - t)
            pts_.append((x, y))
        s.add(f'<path d="{smooth_path(pts_, close=False)}" stroke="{c["string"]}" stroke-width="1.6" fill="none"/>')
        for k in range(1, nflags):
            x, y = pts_[k]
            w, h = 15, 19
            sk = g.uniform(-3, 3)
            col = c["flags"][k % 5]
            s.p(path([(x - w / 2, y), (x + w / 2, y + 1), (x + w / 2 + sk, y + h), (x - w / 2 + sk, y + h - 1)]), col)
    string(cx, cy - 138, 860, 744, 40, 22, 1)
    string(cx, cy - 130, 1600, 640, 30, 14, 2)
    string(cx, cy - 120, 1040, 716, 22, 10, 3)
    return s.text()


if __name__ == "__main__":
    t = render_all(build, "everest", "dusk")
    print("mean s", sum(t) / len(t))
