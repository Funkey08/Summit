"""Jbel Toubkal from Imlil (late December), as a golden-age travel poster.

Run: nice uv run --with numpy --with pillow --with skia-python python toubkal.py
References: references/toubkal/notes.md; ref-1/ref-2 (a long serrated dark grey-brown wall at the valley head, snow in
couloirs and on ledges with dark rock ribs between, fading downward in fingers), ref-3 (bare ochre valley sides in a
V, the wide grey-pink boulder bed of the Mizane, Aroumd's pink-brown flat-roofed houses tiered on a spur), ref-6 (the
Kasbah du Toubkal lit on its knoll at night).
The massif is the data ridge (layer 2) with its height above the foot raised by a bell about the summit (poster
licence: from Imlil the summit barely stands out of the crest, notes); the valley sides (layer 3) are pressed down
0.7x toward the frame bottom so the whole wall shows above the V. Winter: bare poplars and walnuts, brown terraces.
"""
import math
import random
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from poster import (Svg, load_peak, ridge_pts, path, smooth_path, stars, render_all, dp)
import galib  # noqa: E402  (c3: motion marks for the summit-looks/2 export)
from denali import spurs, flutes

PEAK = load_peak("toubkal")
RAW2 = PEAK["layers"][2]["ridge"]
RAW3 = PEAK["layers"][3]["ridge"]
FOOT = 500.0
_SI = min(range(401), key=lambda i: RAW2[i])
SX = _SI * 4.0


def lift(x, y):
    f = 0.92 + 0.26 * math.exp(-((x - SX) / 300.0) ** 2)
    return FOOT - (FOOT - (y + 20)) * f


def massif(tol):
    """c7: the crest broken into small rock teeth (notes: 'many teeth and couloirs rather than one peak'), each a
    low asymmetric notch 14-30 px wide, never a needle."""
    base = [(i * 4.0, lift(i * 4.0, RAW2[i])) for i in range(401)]
    rt = random.Random(3)
    out = []
    nxt = 0.0
    for x, y in base:
        if x >= nxt and 20 < x < 1580:
            w = rt.uniform(14, 30)
            d = rt.uniform(4, 10)
            out += [(x - w * 0.5, y), (x - w * 0.1, y + d), (x + w * 0.15, y + d * 0.4)]
            nxt = x + w + rt.uniform(10, 50)
        else:
            out.append((x, y))
    out.sort(key=lambda p: p[0])
    return dp(out, tol)


def side_y(i):
    return 1000 - (1000 - RAW3[i]) * 0.62 + 30


PAL = {
    "noon": dict(
        sky=[(0, "#2456a4"), (0.6, "#6a9ed2"), (1, "#d8e2e4")],
        rock="#6e5e5c", rock_sh="#4e4250", snow="#fbfaf4", snow_sh="#b8c2dc",
        slope="#c48a58", slope2="#a8704a", slope3="#8c5a40", scree="#c8b4a0", juniper="#4a5a3a", jun_sh="#34402a",
        terr="#9a7450", terr2="#86643f", wall="#6e5038", bed="#b8a8a0", bed2="#9a8a86", stone="#d6c8c0",
        stone_sh="#7a6c6a", poplar="#9a8a7a", poplar_sh="#7a6a60", trunk="#5a4a40", walnut="#8a7a6c",
        house="#b88672", house_sh="#9a6a5a", house2="#c89a7e", win="#4a3430", kasbah="#a8705a", kasbah_sh="#86564a",
        barley="#8a9a4a", water="#8aa6bc", lamp=None, moon=None),
    "night": dict(
        sky=[(0, "#070a28"), (0.6, "#1b1e58"), (1, "#3c3c7e")],
        rock="#2c2a54", rock_sh="#201e44", snow="#d2d8f4", snow_sh="#8a90c4",
        slope="#3a3460", slope2="#2e2a52", slope3="#242046", scree="#4a4876", juniper="#141634", jun_sh="#0e1028",
        terr="#2a2648", terr2="#242040", wall="#1a1834", bed="#44426e", bed2="#36345e", stone="#5a5a88",
        stone_sh="#25234a", poplar="#2e2c52", poplar_sh="#24224a", trunk="#1a1834", walnut="#2a284c",
        house="#3a3460", house_sh="#2c284e", house2="#443e6a", win="#ffcf6a", kasbah="#3e3664", kasbah_sh="#2e2850",
        barley="#24284a", water="#6670a8", lamp="#ffcf6a", moon=(1300, 140)),
    "dawn": dict(
        sky=[(0, "#2c3482"), (0.45, "#7c5ea2"), (0.8, "#eaa08a"), (1, "#f8cc90")],
        rock="#7a5260", rock_sh="#563e56", snow="#ffd8c4", snow_sh="#a898cc",
        slope="#b0705a", slope2="#8e5a4e", slope3="#724a46", scree="#c09a90", juniper="#3a3a34", jun_sh="#2a2a28",
        terr="#7e5a4a", terr2="#6a4a40", wall="#523a34", bed="#a08a90", bed2="#86727c", stone="#c4aeae",
        stone_sh="#5e4a52", poplar="#8a6e6e", poplar_sh="#6a5258", trunk="#4a3438", walnut="#7a6266",
        house="#b07a6e", house_sh="#8a5a56", house2="#c08e7e", win="#3e2a2c", kasbah="#9a6256", kasbah_sh="#784a46",
        barley="#6a6a48", water="#c4a2b0", lamp=None, moon=None),
}


def build(mode, W, H):
    c = PAL[mode]
    s = Svg(W, H)
    s.rect(0, 0, W, H, s.vgrad(c["sky"], 0, 560))
    if c["moon"]:
        moon = c["moon"]
        with galib.mark(s, "stars", "stars"):
            stars(s, random.Random(47), 280, 400, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70 or galib.in_title(x, y))
        galib.glow(s, *moon, 120, "#c9c3ef", 0.35)
        galib.moon(s, {"moon": "#fbf3d6"}, *moon, r=38, phase=0.32, tilt=200)  # G-s1 c5: a crescent lit from the right, like the massif (set stamp)

    # ---- the massif: dark grey-brown rock, shaded spur by spur (light from the right), snow in couloirs and ledges
    pts = massif(1.2)
    dense = massif(0.3)

    def crest(x):
        for (xa, ya), (xb, yb) in zip(dense, dense[1:]):
            if xa <= x <= xb:
                return ya + (yb - ya) * (x - xa) / max(1e-6, xb - xa)
        return dense[0][1] if x < dense[0][0] else dense[-1][1]
    md = path(pts + [(1620, 640), (-20, 640)])
    s.p(md, c["rock"])
    mc = s.clip(md)
    s.add(f'<g clip-path="url(#{mc})">')
    sx, sy = min(pts, key=lambda p: p[1])
    # c8: the rock is shaded with Denali's varied flutes (a few broad shade faces, flutes of varied width and
    # length) -- the even spur shading read as a second comb once the snow was varied
    flutes(s, crest, sx, sy, 600, dict(snow_shade=c["rock_sh"], snow=c["rock"]), random.Random(23))
    # snow: a ragged cap along the crest, then couloir ribbons falling from it in uneven groups (wide ones beside
    # hairlines, never a comb), and a few ledges slanting across the face
    r = random.Random(5)
    cap = []
    x = -20.0
    while x < 1625:
        cap.append((x, crest(x) + r.uniform(24, 52) + 26 * math.exp(-((x - sx) / 260.0) ** 2)))
        x += r.uniform(14, 30)
    s.p(path([(x_, crest(x_) - 8) for x_, _ in cap] + cap[::-1]), c["snow"])
    ax, ay = sx, sy - 300.0
    # c8 (lead: 'the snow streaks are a regular comb'): couloirs at uneven gaps (clustered under the summit, sparse
    # and often bare on the wings), each with its own lean (not one radial fan), some starting lower in their gully,
    # some kinking once where the couloir doglegs
    x = -10.0
    while x < 1610:
        k = math.exp(-((x - sx) / 280.0) ** 2)
        if r.random() < 0.3 + 0.5 * k:
            grp = r.choice([1, 1, 2, 3])
        else:
            grp = 0  # a bare stretch of rock under the cap
        for g in range(grp):
            gx = x + g * r.uniform(12, 30)
            y0 = crest(gx) + r.uniform(8, 26) + (r.uniform(20, 60) if r.random() < 0.3 else 0)
            ln = r.choice([r.uniform(40, 90), r.uniform(90, 160), r.uniform(150, 240)]) * (0.7 + 0.5 * k)
            w = r.choice([r.uniform(6, 9), r.uniform(9, 16), r.uniform(16, 28)])
            dxdy = (gx - ax) / max(40.0, y0 - ay) + r.uniform(-0.32, 0.32)
            kink_t, kink = r.uniform(0.35, 0.7), (r.uniform(-0.5, 0.5) if r.random() < 0.45 else 0.0)
            n = 7
            left, right = [], []
            xx = gx
            for kk in range(n + 1):
                t = kk / n
                yy = y0 + ln * t
                d = max(-0.55, min(0.55, dxdy + (kink if t > kink_t else 0.0)))  # c8b: never near-horizontal
                if kk:
                    xx += d * ln / n + r.uniform(-2, 2) * (kk < n)
                # c8b: narrow where the couloir leaves the cap, widening down the gully to a blunt foot (ribbons
                # widest at the top and pointed below read as icicles hanging from the cap)
                hw = w * (0.22 + 0.78 * t ** 0.7) * (0.75 if t == 1 else 1.0) + 0.6
                left.append((xx - hw, yy))
                right.append((xx + hw, yy))
            dl = max(-0.55, min(0.55, dxdy + kink))
            tip = (xx + dl * ln * 0.02 - w * 0.1, y0 + ln + w * 0.25)
            s.p(path([(gx - w * 0.3, y0 - 14)] + left + [tip] + right[::-1] + [(gx + w * 0.3, y0 - 14)]), c["snow"])
            # each ribbon's left edge in shade (light from the right)
            s.p(path(left + [tip] + [(p[0] + (right[i][0] - p[0]) * 0.4, p[1]) for i, p in enumerate(left)][::-1]),
                c["snow_sh"])
        x += r.uniform(34, 90) if k > 0.3 else r.uniform(60, 170)
    # (c7 draft: slanting snow ledges read as floating white dashes; dropped)
    s.add("</g>")

    # ---- the valley sides (layer 3, pressed down): warm ochre slopes in a V, a nearer rust spur on each side
    side = dp([(i * 4.0, side_y(i)) for i in range(401)], 1.5)
    sd = path(side + [(1620, H + 10), (-20, H + 10)])
    s.p(sd, c["slope"])
    sc = s.clip(sd)
    s.add(f'<g clip-path="url(#{sc})">')

    def side_at(x):
        for (xa, ya), (xb, yb) in zip(side, side[1:]):
            if xa <= x <= xb:
                return ya + (yb - ya) * (x - xa) / max(1e-6, xb - xa)
        return side[-1][1]
    # light from the right: each slope's left-facing faces in shade, as two big calm planes
    s.p(smooth_path([(-20, side_at(0) + 60), (200, side_at(200) + 40), (420, side_at(420) + 70), (560, 700), (300, 760),
                     (-20, 760)]), c["slope2"])
    s.p(smooth_path([(980, side_at(980) + 30), (1160, side_at(1160) + 60), (1330, side_at(1330) + 50), (1620, 640),
                     (1620, 760), (1100, 740)]), c["slope2"])
    rs = random.Random(9)
    # (c7 draft: pale scree triangles and thin rust ledges read as pasted cones and stray dashes; dropped)
    # junipers and holm oaks: dark olive dots spread thinly over both slopes, each standing on the ground
    # (c3 calm: balance +0.61, small shapes 253; 70 dots -> 26 slightly larger ones, the set's grain)
    for _ in range(26):
        jx = rs.uniform(0, 1600)
        top = side_at(jx)
        if 560 < jx < 1000:
            continue
        jy = rs.uniform(top + 25, 760)
        d = 0.55 + 0.45 * (jy - 400) / 360.0
        rr = rs.uniform(4.2, 6.5) * d
        s.p(f"M{jx - rr * 1.6:.1f},{jy + 1:.1f} L{jx + rr * 1.6:.1f},{jy + 1:.1f} L{jx + rr:.1f},{jy + 2.4:.1f} "
            f"L{jx - rr:.1f},{jy + 2.4:.1f} Z", c["slope3"], 'fill-opacity="0.7"')
        s.p(smooth_path([(jx - rr, jy), (jx - rr * 0.9, jy - rr * 1.2), (jx, jy - rr * 2.1), (jx + rr * 0.9, jy - rr * 1.3),
                         (jx + rr, jy)]), c["juniper"])
    s.add("</g>")

    # ---- Aroumd: pink-brown flat-roofed houses tiered up the spur on the right (true scale: 6-12 px at 1.8 km,
    # drawn ~2x as a poster cluster)
    ra = random.Random(17)
    for row in range(4):   # c3 calm: 4 rows of fewer, larger houses (was 5 rows of 13-24 unit boxes)
        yb = 640 - row * 16
        x0 = 1020 + row * 22
        x = x0 + ra.uniform(0, 10)
        wins = []
        while x < x0 + 230 - row * 34:
            w = ra.uniform(22, 36)
            h = ra.uniform(14, 21)
            col = c["house"] if ra.random() < 0.6 else c["house2"]
            s.rect(x, yb - h, w, h + 6, col)
            s.rect(x, yb - h, w * 0.28, h + 6, c["house_sh"])
            if ra.random() < 0.7:
                wins.append((x + w * 0.5, yb - h * 0.6))
            x += w + ra.uniform(-2, 3)
        # c3: windows as accent dashes (3 x 3.5 units), marked as twinkling lights at night (summit-looks/2)
        if c["lamp"]:
            with galib.mark(s, f"aroumd-windows-{row}", "lights"):
                for wx_, wy_ in wins:
                    s.rect(wx_, wy_, 3, 3.5, c["win"])
        else:
            for wx_, wy_ in wins:
                s.rect(wx_, wy_, 3, 3.5, c["win"])

    # ---- the valley floor: brown winter terraces held by stone walls, then the wide boulder bed of the Mizane
    for k, (y0, col) in enumerate([(700, "terr"), (735, "terr2"), (770, "terr"), (808, "terr2"), (846, "terr")]):
        pts_ = [(-20, y0 + 6)] + [(x, y0 + 8 * math.sin(x / 210.0 + k) - (x / 1600.0) * 10) for x in range(0, 1621, 60)]
        s.p(smooth_path(pts_, close=False) + f" L1620,{H + 10} L-20,{H + 10} Z", c[col])
        # c3: walls 6 units (5 app px, the set's grain), not 3: thin walls broke into rows of tiny shapes
        s.p(smooth_path(pts_, close=False) + " " + " ".join(f"L{x},{y + 6}" for x, y in reversed(pts_)) + " Z", c["wall"])
    # winter barley: two green strips lying on terrace treads (most fields are brown stubble in December)
    for (bx, by, bw) in [(120, 722, 160), (1250, 714, 200)]:
        s.p(path([(bx, by), (bx + bw, by - 3), (bx + bw - 6, by + 9), (bx + 4, by + 11)]), c["barley"])
    bed = [(-20, 900), (300, 884), (700, 874), (1000, 878), (1300, 890), (1620, 904)]
    s.p(smooth_path(bed, close=False) + f" L1620,{H + 10} L-20,{H + 10} Z", c["bed"])
    s.p(smooth_path([(-20, 960), (400, 944), (900, 938), (1300, 948), (1620, 964)], close=False)
        + f" L1620,{H + 10} L-20,{H + 10} Z", c["bed2"])
    # the Mizane: a braided winter channel across the bed (two strands joining, ~15 px)
    s.p(smooth_path([(-20, 926), (300, 912), (620, 918), (900, 906), (1200, 916), (1620, 910)], close=False) + " "
        + " ".join(f"L{x},{y}" for x, y in [(1620, 926), (1200, 934), (900, 920), (620, 934), (300, 928), (-20, 944)])
        + " Z", c["water"])
    s.p(path([(560, 934), (700, 940), (860, 928), (980, 921), (990, 926), (870, 936), (700, 949), (560, 941)]), c["water"])
    rb = random.Random(31)
    for _ in range(22):  # boulders thinning toward the far bank, larger nearer the viewer (c3 calm: 56 -> 22)
        bx = rb.uniform(-10, 1610)
        by = 905 + (H - 905) * math.sqrt(rb.random())
        sz = 1.35 * (2.5 + (by - 870) / 22.0 * rb.choice([0.5, 0.8, 1.0, 1.5]))
        s.p(smooth_path([(bx - sz * 1.3, by), (bx - sz, by - sz * 0.8), (bx + sz * 0.3, by - sz), (bx + sz * 1.3, by - sz * 0.4),
                         (bx + sz * 1.2, by)]), c["stone"])
        s.p(path([(bx - sz * 1.3, by), (bx + sz * 1.2, by), (bx + sz * 1.2, by + sz * 0.3), (bx - sz, by + sz * 0.35)]),
            c["stone_sh"])

    # ---- the Kasbah du Toubkal on its knoll left of centre, above the trees
    kx, ky = 560, 672
    s.p(smooth_path([(470, 712), (520, 680), (kx, ky), (610, 682), (660, 712)], close=True), c["slope3"])
    s.rect(kx - 30, ky - 26, 60, 28, c["kasbah"])
    s.rect(kx - 30, ky - 26, 16, 28, c["kasbah_sh"])
    s.rect(kx + 10, ky - 42, 16, 18, c["kasbah"])
    for k in range(4):     # c3 calm: 4 merlons 8 wide (was 6 of 5) and 2 on the tower (was 4 of 2.5)
        s.rect(kx - 29 + k * 16, ky - 31, 8, 5, c["kasbah"])
    for k in range(2):
        s.rect(kx + 10 + k * 10, ky - 46, 6, 4.5, c["kasbah"])
    for (wx, wy) in [(kx - 5, ky - 18), (kx + 6, ky - 18), (kx + 16, ky - 35), (kx - 5, ky - 8), (kx + 18, ky - 10)]:
        s.rect(wx, wy, 3, 3.5, c["win"])

    # ---- bare poplars (Lombardy columns of grey twigs) along the ditches and bare walnut domes, grounded in the
    # terraces; sizes step up with nearness
    rp = random.Random(41)
    for (x0, x1, yb, n, hh) in [(90, 430, 726, 5, 70), (700, 980, 728, 4, 64), (1180, 1540, 764, 5, 96),
                                (60, 330, 880, 4, 150), (1300, 1520, 884, 3, 160)]:
        xs = sorted(rp.uniform(x0, x1) for _ in range(n))
        for x in xs:
            h = hh * rp.uniform(0.75, 1.1)
            w = h * rp.uniform(0.13, 0.17)
            y = yb + rp.uniform(-4, 6)
            s.p(smooth_path([(x - w * 0.5, y - h * 0.08), (x - w, y - h * 0.45), (x - w * 0.55, y - h * 0.85), (x, y - h),
                             (x + w * 0.55, y - h * 0.85), (x + w, y - h * 0.45), (x + w * 0.5, y - h * 0.08)]), c["poplar"])
            s.p(smooth_path([(x - w * 0.5, y - h * 0.08), (x - w, y - h * 0.45), (x - w * 0.55, y - h * 0.85), (x, y - h),
                             (x - w * 0.15, y - h * 0.5), (x - w * 0.1, y - h * 0.08)]), c["poplar_sh"])
            tw = max(3.0, h * 0.035)
            s.rect(x - tw / 2, y - h * 0.1, tw, h * 0.1 + 2, c["trunk"])
    for (x, y, rr_) in [(880, 776, 26), (1010, 790, 34), (560, 852, 44)]:
        s.p(smooth_path([(x - rr_, y - rr_ * 0.35), (x - rr_ * 0.75, y - rr_ * 1.05), (x, y - rr_ * 1.3),
                         (x + rr_ * 0.8, y - rr_ * 1.0), (x + rr_, y - rr_ * 0.35), (x, y - rr_ * 0.2)]), c["walnut"])
        s.rect(x - 2.5, y - rr_ * 0.35, 5, rr_ * 0.35 + 3, c["trunk"])

    if c["lamp"]:
        # designed night: the Kasbah and Aroumd lit (windows above), the massif moonlit from the right; c3: the
        # floodlit haze disc over Aroumd dropped (audit: soft halos), one crisp lamp at the Kasbah gate
        with galib.mark(s, "kasbah-lamp", "lights"):
            galib.glow(s, kx, ky - 22, 60, c["lamp"], 0.28)
    else:
        galib.birds(s, {"bird": "#3a2e34"}, [(1000, 160), (1036, 146), (1070, 172)], s=8, name="choughs")
        galib.smoke(s, {"smoke": "#efe6da"}, kx + 18, ky - 46, h=34, seed=5, name="kasbah-smoke")
    return s.text()


if __name__ == "__main__":
    t = render_all(build, "toubkal", "dawn")
    print("mean s", sum(t) / len(t))
