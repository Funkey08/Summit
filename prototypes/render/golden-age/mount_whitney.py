"""Mount Whitney from Movie Road (Alabama Hills), as a golden-age travel poster.

Run: nice uv run --with numpy --with pillow --with skia-python python mount_whitney.py
References: references/mount-whitney/notes.md; ref-2/ref-4 (the Sierra escarpment as one pale granite wall with a row
of needles, Whitney a blunt block among them, Lone Pine Peak's pyramid on the left; vertical buttresses and couloirs
with snow streaks in winter), ref-1/ref-2/ref-4 (the Alabama Hills: rounded orange-tan granite boulder piles with
dark varnish in the cracks, sagebrush, the pale dirt road), ref-3 (the sagebrush fan and the escarpment's foot).
Poster licence (recorded): the crest's height above its foot is raised by a bell about Whitney's needles (1.14x) and
Lone Pine Peak eased down (0.9x) so the Whitney group is the one focal summit; needles added on the data crest.
"""
import math
import random
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from poster import (Svg, load_peak, path, smooth_path, stars, render_all, dp)
from denali import spurs

PEAK = load_peak("mount-whitney")
RAW = PEAK["layers"][2]["ridge"]
FOOT = 560.0
WX = 760.0  # Whitney (notes: frame x ~750)


def lift(x, y):
    f = 0.9 + 0.24 * math.exp(-((x - WX) / 320.0) ** 2)
    return FOOT - (FOOT - (y + 10)) * f


# the Whitney pinnacles: (x, width, height above the crest); Keeler/Day needles left of Whitney's blunt block
NEEDLES = [(560, 26, 22), (600, 22, 30), (636, 24, 36), (668, 20, 40), (702, 26, 30), (790, 30, 14), (1090, 28, 26),
           (1118, 22, 34), (330, 30, 18), (380, 24, 22)]


def crest_pts():
    base = [(i * 4.0, lift(i * 4.0, RAW[i])) for i in range(401)]
    out = list(base)
    for (nx, nw, nh) in NEEDLES:
        i = int(nx / 4)
        y = base[i][1]
        out += [(nx - nw * 0.5, y + 2), (nx - nw * 0.18, y - nh), (nx + nw * 0.12, y - nh + 3), (nx + nw * 0.5, y + 2)]
    out.sort(key=lambda p: p[0])
    # keep the needles: drop base samples that fall inside a needle's span
    res = []
    for p in out:
        inside = any(abs(p[0] - nx) < nw * 0.5 - 0.1 for nx, nw, _ in NEEDLES)
        is_needle = any(abs(p[0] - (nx + k * nw)) < 0.01 for nx, nw, _ in NEEDLES for k in (-0.5, -0.18, 0.12, 0.5))
        if inside and not is_needle:
            continue
        res.append(p)
    # Whitney's own blunt summit block (flat top with a sheer east face)
    return res


PAL = {
    "noon": dict(
        sky=[(0, "#1f56a8"), (0.6, "#5c96d2"), (1, "#cfe0ea")],
        rock="#a8a6b0", rock_sh="#7c7a90", snow="#fbfaf6", snow_sh="#bcc6e0", fan="#b8a27a", fan2="#a08a66",
        sage="#8a9474", sage_sh="#6a7458", creek="#4a6440", hill="#7a5e48", hill_sh="#5e4638", boulder="#d8a26a",
        boulder_sh="#a86e44", boulder_dk="#7a4a30", road="#e2cfa8", road_sh="#c4ae86", ground="#c8a676",
        ground2="#b48e60", cloud="#fbfaf6", cloud_sh="#cad2e4", lamp=None, moon=None),
    "night": dict(
        sky=[(0, "#070a28"), (0.6, "#1b1e58"), (1, "#3c3c7e")],
        rock="#4a4a80", rock_sh="#34346a", snow="#d2d8f4", snow_sh="#8a90c4", fan="#2c2a52", fan2="#26244a",
        sage="#22264a", sage_sh="#1a1e40", creek="#141634", hill="#201e44", hill_sh="#18163a", boulder="#4a4274",
        boulder_sh="#332e5c", boulder_dk="#221e46", road="#5a5888", road_sh="#44426e", ground="#2e2a54",
        ground2="#26224a", cloud="#8e94cc", cloud_sh="#5c629e", lamp="#ffcf6a", moon=(1330, 130)),
    "dawn": dict(
        sky=[(0, "#2a3a8a"), (0.5, "#6a84c4"), (0.85, "#f0b49a"), (1, "#f8d0a0")],
        rock="#f0b48e", rock_sh="#a87a8a", snow="#ffe4cc", snow_sh="#c8a0b8", fan="#8a6a5a", fan2="#74584c",
        sage="#6a6650", sage_sh="#545040", creek="#3a3a30", hill="#6a4a44", hill_sh="#523a38", boulder="#e89a5e",
        boulder_sh="#a8603e", boulder_dk="#6e3a2c", road="#e8c4a0", road_sh="#c8a07e", ground="#b08060",
        ground2="#986a50", cloud="#ffd8b8", cloud_sh="#c890a6", lamp=None, moon=None),
}


def boulder_pile(s, c, cx, by, w, h, rng):
    """A pile of rounded granite blocks (ref-2/ref-4): pillows of very different sizes placed inside a lumpy dome,
    drawn back to front, lit on the left, varnished shade on the right, a dark crack under each block."""
    blocks = []
    for _ in range(int(6 + w / 40)):
        u = rng.uniform(-1, 1)
        top = h * (1 - u * u) ** 0.8
        bh = rng.uniform(0.3, 0.6) * h
        byy = by - rng.uniform(0, max(0.0, top - bh * 0.7))
        bw = bh * rng.uniform(1.0, 1.8)
        blocks.append((cx + u * w * 0.42, byy, bw, bh))
    blocks.sort(key=lambda b: b[1])
    for (bx, byy, bw, bh) in blocks:
        tilt = rng.uniform(-0.15, 0.15) * bh
        s.p(smooth_path([(bx - bw * 0.5, byy), (bx - bw * 0.55, byy - bh * 0.5 + tilt), (bx - bw * 0.28, byy - bh * 0.95 + tilt),
                         (bx + bw * 0.15, byy - bh - tilt * 0.5), (bx + bw * 0.48, byy - bh * 0.6 - tilt), (bx + bw * 0.5, byy)]),
            c["boulder"])
        s.p(smooth_path([(bx + bw * 0.12, byy), (bx + bw * 0.3, byy - bh * 0.5), (bx + bw * 0.22, byy - bh * 0.92 - tilt * 0.4),
                         (bx + bw * 0.48, byy - bh * 0.6 - tilt), (bx + bw * 0.5, byy)]), c["boulder_sh"])
        s.p(path([(bx - bw * 0.46, byy - 1.5), (bx + bw * 0.48, byy - 1.5), (bx + bw * 0.4, byy + 1.5), (bx - bw * 0.4, byy + 1.5)]),
            c["boulder_dk"])


def build(mode, W, H):
    c = PAL[mode]
    s = Svg(W, H)
    s.rect(0, 0, W, H, s.vgrad(c["sky"], 0, 620))
    if c["moon"]:
        moon = c["moon"]
        stars(s, random.Random(53), 280, 400, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70)
        s.circle(*moon, 120, s.rgrad([(0, "#c9c3ef", 0.35), (1, "#c9c3ef", 0)], *moon, 120))
        s.circle(*moon, 42, "#fbf3d6")

    # ---- the escarpment: pale granite, buttresses shaded spur by spur, snow streaks in the couloirs
    cp = crest_pts()
    pts = dp(cp, 0.8)
    dense = cp

    def crest(x):
        for (xa, ya), (xb, yb) in zip(dense, dense[1:]):
            if xa <= x <= xb:
                return ya + (yb - ya) * (x - xa) / max(1e-6, xb - xa)
        return dense[0][1] if x < dense[0][0] else dense[-1][1]
    md = path(pts + [(1620, 660), (-20, 660)])
    s.p(md, c["rock"])
    mc = s.clip(md)
    s.add(f'<g clip-path="url(#{mc})">')
    sx, sy = WX, crest(WX)
    # c7b: broad buttress faces of very different widths (a comb of equal spurs read as a curtain): each buttress's
    # shaded left face runs from a crest notch to the foot, its edge stepping a little
    rbf = random.Random(61)
    x = -30.0
    while x < 1620:
        wtop = rbf.uniform(6, 18)
        wbot = rbf.choice([rbf.uniform(30, 60), rbf.uniform(60, 110), rbf.uniform(110, 170)])
        y0 = crest(x) + 4
        lean = (x - sx) * 0.05
        pts_r, pts_l = [], []
        for k in range(9):
            t = k / 8
            yy = y0 + (650 - y0) * t
            xc = x + lean * t + rbf.uniform(-3, 3) * (0 < k < 8)
            pts_r.append((xc, yy))
            pts_l.append((xc - (wtop + (wbot - wtop) * t ** 0.8) * (0.85 if k % 3 == 1 else 1.0), yy))
        s.p(path(pts_r + pts_l[::-1]), c["rock_sh"])
        x += wbot + rbf.uniform(40, 160)
    r = random.Random(7)
    ax, ay = sx, sy - 1400.0
    x = -10.0
    while x < 1610:
        grp = r.choice([1, 2, 2, 3])
        for g in range(grp):
            gx = x + g * r.uniform(12, 22)
            y0 = crest(gx) + r.uniform(14, 40)
            ln = r.choice([r.uniform(40, 80), r.uniform(70, 130), r.uniform(110, 170)])
            w = r.choice([r.uniform(4, 7), r.uniform(7, 11), r.uniform(10, 16)])
            dxdy = (gx - ax) / max(40.0, y0 - ay)
            left, right = [], []
            for k in range(7):
                t = k / 6
                yy = y0 + ln * t
                xx = gx + dxdy * ln * t + r.uniform(-2, 2) * (0 < k < 6)
                hw = w * (0.35 + 0.65 * math.sin(math.pi * min(1.0, 0.15 + t * 0.95))) * (1 - 0.6 * t) + 0.6
                left.append((xx - hw, yy))
                right.append((xx + hw, yy))
            tip = (gx + dxdy * ln * 1.06, y0 + ln * 1.06)
            s.p(path([(gx, y0 - 10)] + left + [tip] + right[::-1]), c["snow"])
            s.p(path(left + [tip] + [(p[0] + (right[i][0] - p[0]) * 0.4, p[1]) for i, p in enumerate(left)][::-1]),
                c["snow_sh"])
        x += r.uniform(40, 105)
    s.add("</g>")
    # the escarpment's foot fades into the bright desert air (a smooth poster gradient, crisp edges kept)
    s.rect(0, 420, W, 200, s.vgrad([(0, c["fan"], 0.0), (1, c["fan"], 0.55)], 420, 620))
    # ---- the sagebrush fan rising to the escarpment's foot, Lone Pine Creek's thin line of trees
    s.p(smooth_path([(-20, 600), (400, 596), (800, 604), (1200, 598), (1620, 606)], close=False)
        + f" L1620,{H + 10} L-20,{H + 10} Z", c["fan"])
    s.p(smooth_path([(-20, 640), (500, 634), (1000, 642), (1620, 636)], close=False)
        + f" L1620,{H + 10} L-20,{H + 10} Z", c["fan2"])
    rc = random.Random(13)
    x = 420.0
    while x < 980:
        y = 612 + (x - 420) * 0.02
        h = rc.uniform(6, 11)
        s.p(smooth_path([(x - h * 0.7, y), (x - h * 0.6, y - h * 0.7), (x, y - h), (x + h * 0.6, y - h * 0.7), (x + h * 0.7, y)]),
            c["creek"])
        x += rc.uniform(6, 14)

    # ---- the Alabama Hills: a darker rough ridge, then the rounded orange-tan boulder piles
    s.p(smooth_path([(-20, 680), (160, 654), (330, 668), (520, 690), (700, 676), (900, 694), (1100, 672), (1300, 660),
                     (1480, 676), (1620, 668)], close=False) + f" L1620,{H + 10} L-20,{H + 10} Z", c["hill"])
    s.p(smooth_path([(-20, 720), (300, 714), (700, 724), (1100, 716), (1620, 726)], close=False)
        + f" L1620,{H + 10} L-20,{H + 10} Z", c["ground2"])
    rb = random.Random(19)
    for (cx, by, w, h) in [(130, 760, 260, 120), (420, 740, 150, 60), (1150, 748, 200, 80), (1440, 770, 300, 150)]:
        boulder_pile(s, c, cx, by, w, h, rb)
    s.p(smooth_path([(-20, 790), (400, 780), (900, 786), (1300, 778), (1620, 792)], close=False)
        + f" L1620,{H + 10} L-20,{H + 10} Z", c["ground"])
    # Movie Road: a pale dirt road winding from the bottom toward the hills
    road_l = [(520, H + 10), (600, 960), (700, 900), (740, 850), (760, 812), (800, 790)]
    road_r = [(808, 790), (774, 812), (762, 850), (742, 900), (700, 960), (690, H + 10)]
    s.p(smooth_path(road_l + road_r, close=True), c["road"])
    s.p(smooth_path([(540, H + 10), (612, 962), (708, 902), (748, 852), (766, 812), (800, 791), (770, 812), (752, 852),
                     (716, 904), (640, 966), (590, H + 10)], close=True), c["road_sh"])
    # sagebrush: low grey-green mounds in loose clumps, sized by distance, each on the ground
    rs = random.Random(29)
    clumps = [(rs.uniform(0, 1600), 0) for _ in range(18)]
    for _ in range(110):
        cx_, _ = clumps[rs.randrange(len(clumps))]
        x = cx_ + rs.gauss(0, 60)
        y = 800 + (H - 800) * math.sqrt(rs.random())
        if 480 < x < 860 and y > 790:
            continue
        sz = 4 + (y - 790) / 10.0 * rs.choice([0.5, 0.8, 1.0, 1.4])
        col = c["sage"] if rs.random() < 0.7 else c["sage_sh"]
        s.p(smooth_path([(x - sz * 1.4, y), (x - sz, y - sz * 0.7), (x - sz * 0.2, y - sz), (x + sz * 0.7, y - sz * 0.8),
                         (x + sz * 1.4, y)]), col)
    # a big near boulder formation entering from the right (the classic Movie Road repoussoir, ref-1/ref-4)
    boulder_pile(s, c, 1500, 1010, 380, 300, random.Random(71))
    if c["lamp"]:
        # designed night: a line of headlamps climbing the Mountaineers' route toward the crest, and a camper's light
        for k in range(6):
            hx, hy = 690 + k * 9, 470 - k * 22
            s.circle(hx, hy, 6, s.rgrad([(0, c["lamp"], 0.5), (1, c["lamp"], 0)], hx, hy, 6))
            s.circle(hx, hy, 1.6, c["lamp"])
        s.circle(1180, 742, 26, s.rgrad([(0, c["lamp"], 0.3), (1, c["lamp"], 0)], 1180, 742, 26))
        s.rect(1170, 734, 18, 9, c["road_sh"])
        s.rect(1174, 736, 4, 3, c["lamp"])
    return s.text()


if __name__ == "__main__":
    t = render_all(build, "mount-whitney", "dawn")
    print("mean s", sum(t) / len(t))
