"""Mount Whitney from Movie Road (Alabama Hills), as a golden-age travel poster.

Run: nice uv run --with numpy --with pillow --with skia-python python mount_whitney.py
References: references/mount-whitney/notes.md; ref-2/ref-4 (the Sierra escarpment as one pale granite wall with a row
of needles, Whitney a blunt block among them, Lone Pine Peak's pyramid on the left; vertical buttresses and couloirs
with snow streaks in winter), ref-1/ref-2/ref-4 (the Alabama Hills: rounded orange-tan granite boulder piles with
dark varnish in the cracks, sagebrush, the pale dirt road), ref-3 (the sagebrush fan and the escarpment's foot).
Poster licence (recorded): the skyline is hand-traced from ref-2/ref-4 (Lone Pine Peak's pyramid left, the needles and
Whitney's flat block with its sheer east edge centre-right, Russell's double top right) with Whitney drawn as the
highest point, although from Movie Road Lone Pine Peak and Russell stand a little higher in the frame.
"""
import math
import random
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from poster import (Svg, load_peak, path, smooth_path, stars, render_all, dp)


PEAK = load_peak("mount-whitney")
FOOT = 600.0
WX = 930.0  # Whitney's summit block (centre-right)

# c8 rebuild (lead + handoff: 'the wall is one flat mid-grey with no value structure; Lone Pine Peak a distinct
# pyramid on the left; ribbons hang like icicles; the needle group small'): the skyline is hand-traced from ref-2 /
# ref-4 instead of the data line. Far: the Whitney crest -- Muir and the needles (Keeler, Day) left of Whitney's broad
# block with its sheer east (right) edge, Russell's double top to the right. Near: Lone Pine Peak's big pyramid
# on the left. Poster licence (recorded): Whitney is drawn as the highest point (from Movie Road Lone Pine Peak and
# Russell appear a little higher, notes table).
FAR = [(520, 400), (580, 372), (640, 352), (690, 330), (722, 318), (738, 296), (748, 304), (762, 282), (772, 292),
       (786, 270), (797, 286), (810, 262), (822, 280), (836, 254), (848, 272), (862, 246), (874, 262), (888, 236),
       (900, 214), (912, 208), (958, 204), (980, 210), (990, 222), (996, 250), (1010, 266), (1040, 262), (1066, 274),
       (1092, 300), (1124, 296), (1150, 270), (1166, 258), (1178, 266), (1192, 252), (1206, 262), (1226, 288),
       (1262, 304), (1310, 300), (1350, 318), (1400, 330), (1442, 322), (1480, 340), (1540, 336), (1620, 352)]
LPP = [(-20, 330), (40, 300), (110, 268), (170, 250), (214, 238), (236, 242), (262, 236), (290, 256), (330, 284),
       (380, 318), (440, 356), (500, 398), (560, 444), (620, 492), (680, 548), (720, 600)]


def poly_fn(pts):
    def f(x):
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            if xa <= x <= xb:
                return ya + (yb - ya) * (x - xa) / max(1e-6, xb - xa)
        return pts[0][1] if x < pts[0][0] else pts[-1][1]
    return f


PAL = {
    "noon": dict(
        sky=[(0, "#1f56a8"), (0.6, "#5c96d2"), (1, "#cfe0ea")],
        rock="#c2c0cc", rock_sh="#9a98b0", near="#b2a8a6", near_mid="#978c92", near_sh="#6e6878", snow="#fbfaf6", snow_sh="#bcc6e0", foot="#ad9f94", foot_sh="#8c8090", fan="#b8a27a", fan2="#a08a66",
        sage="#8a9474", sage_sh="#6a7458", creek="#4a6440", hill="#7a5e48", hill_sh="#5e4638", boulder="#d8a26a",
        boulder_sh="#a86e44", boulder_dk="#7a4a30", road="#e2cfa8", road_sh="#c4ae86", ground="#c8a676",
        ground2="#b48e60", cloud="#fbfaf6", cloud_sh="#cad2e4", lamp=None, moon=None),
    "night": dict(
        sky=[(0, "#070a28"), (0.6, "#1b1e58"), (1, "#3c3c7e")],
        rock="#5c5e96", rock_sh="#3e4076", near="#4a4a84", near_mid="#3c3c72", near_sh="#2a2a58", snow="#d2d8f4", snow_sh="#8a90c4", foot="#3a3a6a", foot_sh="#2e2e5a", fan="#2c2a52", fan2="#26244a",
        sage="#22264a", sage_sh="#1a1e40", creek="#141634", hill="#201e44", hill_sh="#18163a", boulder="#4a4274",
        boulder_sh="#332e5c", boulder_dk="#221e46", road="#5a5888", road_sh="#44426e", ground="#2e2a54",
        ground2="#26224a", cloud="#8e94cc", cloud_sh="#5c629e", lamp="#ffcf6a", moon=(1330, 130)),
    "dawn": dict(
        sky=[(0, "#2a3a8a"), (0.5, "#6a84c4"), (0.85, "#f0b49a"), (1, "#f8d0a0")],
        rock="#f4bc94", rock_sh="#b8848e", near="#e6a686", near_mid="#c4867e", near_sh="#86607a", snow="#ffe4cc", snow_sh="#c8a0b8", foot="#c08a78", foot_sh="#94687a", fan="#8a6a5a", fan2="#74584c",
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

        def shape(ox, oy, k):
            return [(bx + ox - bw * 0.5 * k, byy + oy), (bx + ox - bw * 0.55 * k, byy + oy - bh * 0.5 * k + tilt),
                    (bx + ox - bw * 0.28 * k, byy + oy - bh * 0.95 * k + tilt), (bx + ox + bw * 0.15 * k, byy + oy - bh * k - tilt * 0.5),
                    (bx + ox + bw * 0.48 * k, byy + oy - bh * 0.6 * k - tilt), (bx + ox + bw * 0.5 * k, byy + oy)]
        # c8: the varnished shade is the block itself, the lit skin an offset copy clipped to it, so the shade is
        # one smooth crescent on the right and underside (separate shade wedges read as teeth)
        bd = smooth_path(shape(0, 0, 1.0))
        s.p(bd, c["boulder_sh"])
        bc = s.clip(bd)
        s.add(f'<g clip-path="url(#{bc})">')
        s.p(smooth_path(shape(-bw * 0.2, -bh * 0.1, 1.0)), c["boulder"])
        s.add("</g>")
        s.p(path([(bx - bw * 0.46, byy - 1.5), (bx + bw * 0.48, byy - 1.5), (bx + bw * 0.4, byy + 1.5), (bx - bw * 0.4, byy + 1.5)]),
            c["boulder_dk"])


def couloir(s, c, x0, y0, ln, w, dx, rng):
    """c8: a snow couloir as in ref-2/ref-4: narrow where it leaves a notch, widening down the gully into a rounded
    apron (the old ribbons were widest at the top and read as icicles hanging from the crest)."""
    left, right = [], []
    n = 8
    xx = x0
    for k in range(n + 1):
        t = k / n
        yy = y0 + ln * t
        if k:
            xx += dx * ln / n + rng.uniform(-1.5, 1.5) * (k < n)
        hw = w * (0.12 + 0.88 * t ** 0.8)
        left.append((xx - hw, yy))
        right.append((xx + hw * 0.85, yy))
    bot = (xx - w * 0.1, y0 + ln + w * 0.55)
    s.p(smooth_path([(x0, y0 - 4)] + right + [bot] + left[::-1]), c["snow"])
    s.p(smooth_path([(x0, y0 - 4)] + [(p[0] + (right[i][0] - p[0]) * 0.32, p[1]) for i, p in enumerate(left)]
                    + [bot] + left[::-1]), c["snow_sh"])


def snow_band(fn, x0, x1, dfn, rng):
    """c8: the winter snow of ref-2 as one band under a skyline: its lower edge ragged, with tongues down the gullies
    and rock bays between (one calm mass, not drips)."""
    edge = []
    x = x0
    while x <= x1:
        d = dfn(x) * rng.uniform(0.9, 1.1)
        if rng.random() < 0.3:
            w = rng.uniform(18, 34)
            ext = rng.uniform(0.25, 0.6) * d
            # a blunt, lopsided trapezoid tongue (narrow pointed ones read as icicles, smoothed ones as drips)
            edge += [(x - w, fn(x - w) + d), (x - w * 0.55, fn(x) + d + ext * 0.9), (x + w * 0.35, fn(x) + d + ext),
                     (x + w, fn(x + w) + d)]
            x += w + rng.uniform(30, 60)
        else:
            edge.append((x, fn(x) + d))
            x += rng.uniform(30, 60)
    return path([(x0 - 30, -60)] + edge + [(x1 + 30, -60)])


def build(mode, W, H):
    c = PAL[mode]
    s = Svg(W, H)
    s.rect(0, 0, W, H, s.vgrad(c["sky"], 0, 620))
    if c["moon"]:
        moon = c["moon"]
        stars(s, random.Random(53), 280, 400, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70)
        s.circle(*moon, 120, s.rgrad([(0, "#c9c3ef", 0.35), (1, "#c9c3ef", 0)], *moon, 120))
        s.circle(*moon, 42, "#fbf3d6")

    # ---- the escarpment (far): pale granite crest, buttresses of varied width shaded on their left, snow lying in
    # the couloirs (each starts below a notch, widest at the gully's head, narrowing down; never from the skyline)
    far = poly_fn(FAR)
    fd = path([(-20, 420)] + FAR + [(1620, 660), (-20, 660)])
    s.p(fd, c["rock"])
    mc = s.clip(fd)
    s.add(f'<g clip-path="url(#{mc})">')
    sx, sy = WX, far(WX)

    def cols(colour, broad_only=False):
        # c9 (lead: 'a curtain of evenly spaced grey pillars'): hand-placed buttress faces instead of a regular
        # column loop. A few broad shaded faces dominate (under the needles, under Russell, far right), each
        # starting at a skyline notch and fanning out to the foot with a stepped right edge (a buttress edge,
        # not a parallel-sided strip); only three narrow gullies, at uneven gaps, between them.
        rbf = random.Random(61)
        faces = [(704, -96, 40), (786, -30, 104), (874, -64, 18), (1066, -72, 30), (1126, -54, 132),
                 (1352, -74, 40), (1486, -84, 70)]
        for xt, dl, dr in faces:
            y0 = far(xt) + 2
            lean = (xt - sx) * 0.03
            left, right = [], []
            for k in range(7):
                t = k / 6
                yy = y0 + (650 - y0) * t
                xc = xt + lean * t
                left.append((xc + dl * t ** 0.9 + rbf.uniform(-2, 2) * (0 < k < 6), yy))
                step = 0.82 if k in (2, 4) else 1.0  # stepped buttress edge
                right.append((xc + 3 + dr * (t ** 0.75) * step, yy))
            if broad_only and xt != 1126:
                continue  # c10: buttress shade stays on the rock (in the snow its wedges read as pale ribbons); only the
                # summit block east face and the broad face under Russell carry snow shade
            s.p(path(right + left[::-1]), colour)
        # Whitney's sheer east face: one calm shade plane under the block's right edge (ref-2: the summit block)
        s.p(path([(990, 222), (996, 250), (1010, 266), (1034, 420), (1046, 650), (966, 650), (972, 420), (982, 300)]),
            colour)
    cols(c["rock_sh"])
    # winter snow (ref-2): one band under the crest, deepest under Whitney, tongues down the gullies; the buttress
    # shade continues through it as blue snow shade
    sb = snow_band(far, 520, 1620, lambda x: 70 + 50 * math.exp(-((x - sx) / 260.0) ** 2), random.Random(7))
    s.p(sb, c["snow"])
    sbc = s.clip(sb)
    s.add(f'<g clip-path="url(#{sbc})">')
    cols(c["snow_sh"], broad_only=True)
    s.add("</g>")
    s.add("</g>")
    # c10 (lead: 'pale translucent vertical ribbons remain below the snow'): the faded feet of the buttress shade
    # read as see-through ribbons. The escarpment's foot now stands behind an opaque band of lower granite
    # foothills (ref-2: the lower slopes and moraines between the wall and the fan), so every buttress ends on
    # solid ground and the shade planes stop well below the snow as rock, not as a fading strip.
    ft = [(400, 560), (520, 546), (620, 534), (720, 540), (820, 526), (930, 534), (1040, 522), (1150, 532),
          (1260, 520), (1380, 530), (1500, 518), (1620, 528)]
    s.p(smooth_path(ft, close=False) + " L1620,660 L400,660 Z", c["foot"])
    # a nearer, lower row of the same foothills in shade (far light, near dark; no repeated stripes)
    ft2 = [(400, 580), (560, 572), (700, 566), (860, 576), (1000, 562), (1140, 572), (1300, 560), (1460, 570),
           (1620, 562)]
    s.p(smooth_path(ft2, close=False) + " L1620,660 L400,660 Z", c["foot_sh"])

    # ---- Lone Pine Peak (near, left): a big pyramid, its west facet in shade, the lit front face and one
    # mid-tone facet under the north-east ridge, snowed from the ridges down like the crest behind
    near = poly_fn(LPP)
    ld = path(LPP + [(720, 660), (-20, 660)])
    s.p(ld, c["near"])
    lc = s.clip(ld)
    s.add(f'<g clip-path="url(#{lc})">')
    west = path([(-20, 330), (40, 300), (110, 268), (170, 250), (214, 238), (226, 300), (190, 380), (150, 470),
                 (120, 560), (90, 660), (-20, 660)])
    s.p(west, c["near_sh"])
    s.p(path([(262, 236), (290, 256), (330, 284), (380, 318), (440, 356), (500, 398), (560, 444), (620, 492),
              (680, 548), (720, 600), (720, 660), (520, 660), (430, 520), (340, 380), (290, 290)]), c["near_mid"])
    lb = snow_band(near, -20, 560, lambda x: 34 + 76 * math.exp(-((x - 236) / 200.0) ** 2), random.Random(11))
    s.p(lb, c["snow"])
    lbc = s.clip(lb)
    s.add(f'<g clip-path="url(#{lbc})">')
    s.p(west, c["snow_sh"])
    s.add("</g>")
    s.add("</g>")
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
        # eve c4 (smooth domes read as hats/mushrooms): a low ragged sagebrush with small twiggy lobes and a shaded
        # base, lobes from a per-bush rng so the scene's own draws stay put
        rl = random.Random(int(x * 13 + y * 7))
        n_ = 9
        top_ = []
        for j in range(n_ + 1):
            u = j / n_
            env = math.sin(math.pi * u) ** 0.5
            top_.append((x - sz * 1.4 + 2.8 * sz * u, y - sz * env * (0.8 + 0.2 * (j % 2) + rl.uniform(-0.08, 0.08))))
        s.p(path([(x - sz * 1.4, y)] + top_ + [(x + sz * 1.4, y)]), col)
        s.p(path([(x - sz * 1.3, y), (x - sz * 0.6, y - sz * 0.32), (x + sz * 0.5, y - sz * 0.28), (x + sz * 1.3, y)]),
            c["sage_sh"])
    # a big near boulder formation entering from the right (the classic Movie Road repoussoir, ref-1/ref-4)
    # c9: the near pile was ~2x the hills' piles over a short gap (lead: 'very large vs the others'); smaller and
    # further right so it frames the corner as the nearest pile instead of a second mountain
    boulder_pile(s, c, 1420, 1010, 200, 205, random.Random(71))
    if c["lamp"]:
        # designed night: a line of headlamps climbing the Mountaineers' route toward the crest, and a camper's light
        for k in range(6):
            hx, hy = 1046 - k * 7, 452 - k * 24
            s.circle(hx, hy, 6, s.rgrad([(0, c["lamp"], 0.5), (1, c["lamp"], 0)], hx, hy, 6))
            s.circle(hx, hy, 1.6, c["lamp"])
        s.circle(1180, 742, 26, s.rgrad([(0, c["lamp"], 0.3), (1, c["lamp"], 0)], 1180, 742, 26))
        s.rect(1170, 734, 18, 9, c["road_sh"])
        s.rect(1174, 736, 4, 3, c["lamp"])
    return s.text()


if __name__ == "__main__":
    t = render_all(build, "mount-whitney", "dawn")
    print("mean s", sum(t) / len(t))
