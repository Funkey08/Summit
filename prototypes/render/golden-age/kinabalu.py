"""Mount Kinabalu from Kundasang, as a golden-age travel poster.

Run: nice uv run --with numpy --with pillow --with skia-python python kinabalu.py
References: references/kinabalu/notes.md; ref-1 (sunrise from Kundasang: a long granite crown cut into spires,
Low's Peak a blunt knob left of centre, a large pale slab on the south-west face at the left end, dark water streaks,
gold rock at sunrise, the cloud belt lying on the forest below the rock on the right), ref-2 (daytime: grey granite,
the serrated ridge descending to the right, dark forest belt, Kundasang's coloured tin roofs and a pine), ref-3
(shophouses with red/green/blue gable roofs), ref-4 (Araucaria and the cloud belt), ref-5 (terraced farm hills).
The massif is the data ridge (layer 2) drawn 1.15x about its foot under Low's Peak (same proportions), with
granite spires added along the crown, never above Low's Peak (notes fault 2). No snow (equatorial).
"""
import math
import random
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from poster import (Svg, load_peak, path, smooth_path, stars, render_all, cloud_mass)

PEAK = load_peak("kinabalu")
RAW = PEAK["layers"][2]["ridge"]
HZ = 630.0
SXD = RAW.index(min(RAW)) * 4.0          # Low's Peak in the data frame (x 1080)
K = 1.15


SHIFT = -150.0                            # poster framing: the whole crown and its eastern descent in frame


def mx(x):
    return SXD + (x - SXD) * K + SHIFT


def my(y):
    return HZ + (y - HZ) * K


PAL = {
    "noon": dict(
        sky=[(0, "#2b62ae"), (0.55, "#6ea4d6"), (1, "#d6e6ee")],
        far="#8fa6c0", rock="#9a9c9e", rock_lit="#c4c4bc", rock_sh="#6c7486", streak="#5a6070", scar="#dcd8cc",
        scrub="#1e3a34", forest="#2a4e48", forest_lit="#3e6a48", spur="#30584a", spur_sh="#264640",
        hill="#6a8c4c", hill2="#46663e", plot=["#86a656", "#7a9a4e", "#98ac60", "#9c7a4e"], shelter="#eef0ea", road="#cdbf98",
        lawn="#587a40", lawn2="#4a6a38", wall=["#f0e6cc", "#e8d6c0", "#d6e4dc", "#f2dcc6"],
        roof=["#b8402e", "#3e7a52", "#3c6a9c", "#c4562e"], tree="#1e3a28", tree2="#2c4c32", trunk="#4a3428",
        cloud="#fbfaf6", cloud_sh="#c6d2e2", light="right", moon=None, lamp=None),
    "night": dict(
        sky=[(0, "#080b2a"), (0.55, "#1c2058"), (1, "#3c3f7e")],
        far="#2a2c62", rock="#5a5e98", rock_lit="#8e92c8", rock_sh="#363a72", streak="#2a2c5c", scar="#a6aad6",
        scrub="#101232", forest="#161a44", forest_lit="#20255a", spur="#1a1e4c", spur_sh="#14173e",
        hill="#1e2350", hill2="#191d46", plot=["#232a5a", "#283060", "#1f2652", "#2a2650"], shelter="#4a4e86", road="#3c3e72",
        lawn="#181c44", lawn2="#13163a", wall=["#2a2c58", "#2c2a54", "#262c56", "#2e2a52"],
        roof=["#3a2a4e", "#22304e", "#223058", "#3c2c4c"], tree="#0a0b22", tree2="#10122e", trunk="#0c0c22",
        cloud="#7e84c0", cloud_sh="#565c98", light="right", moon=(1390, 132), lamp="#ffd88a"),
    "dawn": dict(
        sky=[(0, "#2c3482"), (0.45, "#7c5ea2"), (0.8, "#eaa08a"), (1, "#f8cc90")],
        far="#9a7aa6", rock="#c0805e", rock_lit="#f0b878", rock_sh="#7a5470", streak="#6a4060", scar="#ffd8a8",
        scrub="#1e2232", forest="#283040", forest_lit="#34404c", spur="#2e3644", spur_sh="#262c3a",
        hill="#3e4a46", hill2="#34403e", plot=["#4a5a46", "#56664a", "#425040", "#6a5446"], shelter="#c8b8c0", road="#8a7470",
        lawn="#3a4440", lawn2="#30383a", wall=["#d8b8a8", "#ccb0a8", "#bcb8b0", "#d8b4a0"],
        roof=["#9a3a34", "#3a5a4c", "#3a4c78", "#a04a34"], tree="#161a22", tree2="#1e2430", trunk="#2a2226",
        cloud="#ffd4b8", cloud_sh="#b88aa4", light="right", moon=None, lamp="#ffcf86"),
}


def crest_y(x):
    """The massif's crest at frame x (data ridge, scaled about Low's Peak's foot)."""
    xd = SXD + (x - SHIFT - SXD) / K
    extra = max(0.0, xd - 1599.0) * 0.42      # past the data frame the eastern ridge keeps descending (ref-2)
    i = max(0.0, min(399.999, xd / 4.0))
    a = int(i)
    t = i - a
    return my(RAW[a] * (1 - t) + RAW[a + 1] * t + extra)


def build(mode, W, H):
    c = PAL[mode]
    s = Svg(W, H)
    s.rect(0, 0, W, H, s.vgrad(c["sky"], 0, 640))
    if c["moon"]:
        moon = c["moon"]
        stars(s, random.Random(61), 300, 460, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70)
        s.circle(*moon, 120, s.rgrad([(0, "#c9c3ef", 0.35), (1, "#c9c3ef", 0)], *moon, 120))
        s.circle(*moon, 42, "#fbf3d6")
    sx, sy = mx(SXD), my(min(RAW))

    # ---- far blue hills (layer 1) showing to the right of the massif's descending ridge
    far = [(x, my(PEAK["layers"][1]["ridge"][min(400, int(x / 4))]) - 10) for x in range(0, 1612, 12)]
    s.p(smooth_path(far, close=False) + " L1612,760 L-10,760 Z", c["far"])

    # ---- the granite crown: the data crest with spires added (none rise above Low's Peak)
    rg = random.Random(7)
    out = []
    placed = False
    x = -10.0
    while x <= 1612:
        y = crest_y(x)
        high = y < 360          # spires only on the rock crown
        near_sum = abs(x - sx) < 34
        if high and not near_sum and rg.random() < 0.3:
            # towers of uneven width and height, in loose groups (ref-1: Low's Peak a blunt knob, sharper towers
            # and the Donkey's Ears pair on the right); never a regular comb
            w = rg.choice([rg.uniform(12, 18), rg.uniform(20, 34)])
            right = x > sx
            h = rg.choice([rg.uniform(5, 10), rg.uniform(10, 20), rg.uniform(20, 34)]) * (1.3 if right else 0.8)
            h *= min(1.0, (360 - y) / 40)
            h = min(h, y - sy - 6, w * 1.3)       # towers, not needles
            if h > 4:
                lean = rg.uniform(-0.15, 0.15) * w
                if w > 20 and rg.random() < 0.5:   # a twin-tipped tower
                    out += [(x - w / 2, y), (x - w * 0.3 + lean, y - h), (x - w * 0.1 + lean, y - h * 0.97),
                            (x + lean * 0.5, y - h * 0.7), (x + w * 0.15 + lean, y - h * 0.86),
                            (x + w * 0.3 + lean, y - h * 0.8), (x + w / 2, y + rg.uniform(0, 3))]
                else:
                    out += [(x - w / 2, y), (x - w * 0.15 + lean, y - h), (x + w * 0.12 + lean, y - h * rg.uniform(0.85, 1.0)),
                            (x + w / 2, y + rg.uniform(0, 3))]
                x += w / 2 + rg.choice([rg.uniform(6, 14), rg.uniform(20, 50)])
                continue
        if near_sum and x >= sx - 12 and not placed:
            placed = True
            # Low's Peak: a blunt knob standing a little clear of the plateau
            out += [(sx - 22, sy + 14), (sx - 12, sy + 4), (sx - 4, sy), (sx + 6, sy + 1), (sx + 14, sy + 6),
                    (sx + 22, sy + 16)]
            x = sx + 26
            continue
        out.append((x, y))
        x += rg.uniform(5, 9)
    base = 760
    md = path(out + [(1612, base), (-10, base)])
    s.p(md, c["forest"])
    mc = s.clip(md)
    s.add(f'<g clip-path="url(#{mc})">')

    # the rock zone: from the crest down to a ragged line about 3400 m (slab tongues down, forest up the gullies)
    rr = random.Random(12)
    rock_top = [(x_, y_ - 2) for x_, y_ in out]
    bot = []
    x = -10.0
    tongues = []
    tx = -10.0
    while tx < 1612:
        tx += rr.uniform(80, 180)
        if True:   # c6: only slab aprons; narrow forest gullies read as teeth at this size
            tongues.append((tx, rr.uniform(18, 34), rr.uniform(20, 40)))     # a slab apron (down)
    edge = []
    x = -10.0
    while x <= 1612:
        cy = crest_y(x)
        # the rock reaches lower under the high crown, higher where gullies carry forest (cosine lobes, no teeth)
        depth = max(0.0, 382 - cy) * 1.4 + (18 * math.sin(x / 97.0) + 10 * math.sin(x / 41.0 + 1.3)) * \
            min(1.0, max(0.0, 382 - cy) / 40)
        if depth > 6:
            for (cx_, hw, dd) in tongues:
                if abs(x - cx_) < hw:
                    depth += dd * 0.5 * (1 + math.cos(math.pi * (x - cx_) / hw)) * min(1.0, depth / 60)
            yb = cy + depth
        else:
            yb = cy - 3
        edge.append((x, yb))
        x += 6
    rock = path(rock_top + edge[::-1])
    s.p(rock, c["rock"])
    rc = s.clip(rock)
    s.add(f'<g clip-path="url(#{rc})">')
    # big faces: the left half of the crown faces the sun (east/right light falls on faces turned right); slabby
    # shaded faces hang under the crest on the left of each buttress; vertical, not diagonal wedges (granite)
    fb = random.Random(3)
    xs = sorted(fb.uniform(mx(560), 1560) for _ in range(9))
    for k, x0 in enumerate(xs):
        w = fb.uniform(24, 60)
        y0 = crest_y(x0) - 40
        y1 = crest_y(x0) + fb.uniform(300, 420)      # runs to the rock's foot (clipped), never a flat end mid-face
        lean = fb.uniform(-0.32, -0.12)
        dy = y1 - y0
        # a buttress's shaded west face (ref-1): a plane hanging from a crest notch, widening and leaning down-left
        s.p(path([(x0, y0), (x0 + w * 0.6, y0), (x0 + w * 1.2 + dy * lean * 0.5, y0 + dy * 0.5),
                  (x0 + w * 1.5 + dy * lean, y1), (x0 + dy * lean - w * 0.3, y1),
                  (x0 + dy * lean * 0.5 - w * 0.1, y0 + dy * 0.55)]), c["rock_sh"])
    # the large pale slab on the south-west face at the crown's left end (ref-1, ref-2)
    lx = mx(760)
    s.p(path([(lx - 120, crest_y(lx - 120) + 26), (lx - 30, crest_y(lx - 30) + 10), (lx + 70, crest_y(lx + 70) + 18),
              (lx + 40, crest_y(lx + 40) + 110), (lx - 40, crest_y(lx - 40) + 140), (lx - 130, crest_y(lx - 130) + 90)]),
        c["rock_lit"])
    # lit east-facing slabs of the towers near the summit: leaning wedges tapering down to a point, parallel to
    # the shade planes (ref-1), never upright panels
    for x0, ww, dd in [(sx + 30, 40, 130), (sx + 150, 34, 160), (sx - 140, 46, 140), (sx + 260, 30, 110)]:
        y0 = crest_y(x0) - 10
        ln = -0.22
        s.p(path([(x0, y0), (x0 + ww, y0 + 4), (x0 + ww * 0.6 + dd * ln, y0 + dd), (x0 + dd * ln * 0.6, y0 + dd * 0.6)]),
            c["rock_lit"], 'fill-opacity="0.8"')
    # dark water streaks: long thin vertical stains of varied length under the crest (notes: striped granite)
    st = random.Random(19)
    x = mx(620)
    while x < 1560:
        y0 = crest_y(x) + st.uniform(6, 30)
        ln = st.choice([st.uniform(30, 70), st.uniform(70, 140), st.uniform(120, 200)])
        w = st.uniform(2.6, 6.5)
        s.p(path([(x - w / 2, y0), (x + w / 2, y0), (x + w * 0.15 + 2, y0 + ln), (x - w * 0.15 + 2, y0 + ln)]),
            c["streak"], 'fill-opacity="0.5"')
        x += st.choice([st.uniform(16, 26), st.uniform(36, 60), st.uniform(70, 110)])
    # a few pale 2015 scars: small tapering rockfall wedges, not strips
    for x0, ln in [(sx - 40, 46), (sx + 330, 34)]:
        y0 = crest_y(x0) + 60
        s.p(path([(x0, y0), (x0 + 12, y0 + 2), (x0 + 9, y0 + ln * 0.5), (x0 + 4, y0 + ln), (x0 + 1, y0 + ln * 0.4)]),
            c["scar"], 'fill-opacity="0.85"')
    s.add("</g>")
    # the dark summit-scrub fringe at the rock's foot
    s.p(path([(x_, y_ - 2) for x_, y_ in edge] +
             [(x_, y_ + (5 if y_ > crest_y(x_) + 5 else -2)) for x_, y_ in edge[::-1]]), c["scrub"])
    # (no cloud: a belt drawn at this size read as a snow mound on the forest; the morning view is clear, ref-1)
    # forested spurs falling from the massif: lit east sides, layered (ref-1)
    for pts_, col in [([(560, 470), (700, 450), (860, 500), (960, 560), (1050, 640), (1100, 760), (480, 760)], c["spur"]),
                      ([(960, 520), (1060, 480), (1160, 466), (1300, 462), (1440, 474), (1560, 492), (1612, 500),
                        (1612, 760), (940, 760)], c["spur_sh"]),
                      ([(-10, 430), (120, 440), (300, 470), (480, 520), (620, 600), (700, 760), (-10, 760)],
                       c["spur_sh"])]:
        s.p(smooth_path(pts_), col)
    s.add("</g>")

    # ---- the near forested ridge from the left (layer 3) and the farm hills of Kundasang
    near = [(x, HZ + (PEAK["layers"][3]["ridge"][min(400, int(x / 4))] - HZ) * 0.9 + 30) for x in range(-10, 1620, 20)]
    s.p(smooth_path(near, close=False) + f" L1620,{H + 10} L-10,{H + 10} Z", c["hill2"])
    hd = smooth_path([(-10, 690), (200, 668), (420, 676), (640, 700), (860, 692), (1080, 668), (1300, 660),
                      (1500, 672), (1620, 680)], close=False) + f" L1620,{H + 10} L-10,{H + 10} Z"
    s.p(hd, c["hill"])
    hc = s.clip(hd)
    s.add(f'<g clip-path="url(#{hc})">')
    # contour terraces in patches on the farm hill (ref-5): plots slant with the contour, sparse white shelters
    tp = random.Random(23)
    patches = [(170, 330), (470, 300), (800, 300), (1140, 340), (1450, 240)]  # eve c4: wider, coherent blocks
    for row in range(7):
        y = 702 + row * 16 + row * row * 0.9
        x = tp.uniform(-40, 0)
        while x < 1620:
            w = tp.uniform(30, 80) * (1 + row * 0.08)
            hgt = 8 + row * 1.3
            # eve c4 (scattered plots read as random dashes): terraces only inside the patches, nearly unbroken,
            # so each patch reads as one terraced hillside block following the contour
            inpatch = any(abs(x + w / 2 - px_) < pw / 2 for px_, pw in patches)
            if tp.random() < (0.94 if inpatch else 0.0):
                col = tp.choice(c["plot"])
                dy = 12 * math.sin(x / 240 + row * 0.5)
                dy2 = 12 * math.sin((x + w) / 240 + row * 0.5)
                s.p(path([(x, y + dy), (x + w, y + dy2), (x + w - 4, y + dy2 + hgt), (x + 3, y + dy + hgt)]), col)
                if tp.random() < 0.08 and row > 1:  # a polytunnel: pale lit top, shaded lower half
                    pts_ = [(x + 5, y + dy + 2), (x + w * 0.7, y + dy * 0.7 + dy2 * 0.3 + 2),
                            (x + w * 0.7, y + dy * 0.7 + dy2 * 0.3 + hgt * 0.7), (x + 5, y + dy + hgt * 0.7)]
                    s.p(path(pts_), c["shelter"])
                    s.p(path([(pts_[0][0], pts_[0][1] + hgt * 0.38), (pts_[1][0], pts_[1][1] + hgt * 0.38), pts_[2],
                              pts_[3]]), c["plot"][1], 'fill-opacity="0.55"')
            x += w + tp.uniform(1, 4)
    s.add("</g>")

    # ---- Kundasang town: rows of coloured tin-roofed shophouses and scattered houses (10-16 px at ~1 km)
    tw = random.Random(41)
    lamps = []

    def house(x, yb, w, h, roof, wall, storeys):
        s.rect(x, yb - h, w, h, wall)
        s.p(path([(x - 2, yb - h), (x + w * 0.5, yb - h - w * 0.28), (x + w + 2, yb - h)]), roof)
        s.rect(x - 2, yb - h, w + 4, 2.2, roof)
        for k in range(storeys):
            lamps.append((x + w * tw.uniform(0.2, 0.7), yb - h + 4 + k * (h / storeys)))
    clusters = [(300, 742, 12, 1.0), (560, 756, 8, 1.0), (860, 736, 10, 1.1), (1080, 752, 7, 1.0), (1240, 730, 5, 0.9)]
    for (cx, cy, n, sc) in clusters:
        for k in range(n):
            x = cx + (k - n / 2) * 15 * sc + tw.uniform(-5, 5)
            yb = cy + tw.uniform(-6, 8) + 0.004 * (x - cx) ** 2 * 0.1
            storeys = tw.choice([1, 2, 2, 3])
            w = tw.uniform(11, 16) * sc
            house(x, yb, w, (5 + storeys * 3.6) * sc, tw.choice(c["roof"]), tw.choice(c["wall"]), storeys)
    # small tree clumps between the houses (bananas and ferns read as dark rounded clumps at this distance)
    for k in range(26):
        x = tw.uniform(160, 1400)
        yb = 745 + 14 * math.sin(x / 300) + tw.uniform(-10, 18)
        r = tw.uniform(4, 9)
        s.p(smooth_path([(x - r, yb), (x - r * 0.8, yb - r * 1.1), (x, yb - r * 1.6), (x + r * 0.8, yb - r * 1.2),
                         (x + r, yb)]), c["tree2"])

    # ---- night: warm windows across the town and a few lights scattered over the farm hills, drawn before the near
    # lawn and trees so no light sits on a nearer crown
    if c["lamp"]:
        for (lx_, ly_) in lamps:
            if tw.random() < 0.7:
                s.rect(lx_, ly_, 2.6, 2.2, c["lamp"])
        for k in range(40):
            x = tw.uniform(80, 1560)
            y = tw.uniform(700, 836)
            s.circle(x, y, tw.choice([1.1, 1.4, 1.8]), c["lamp"], f'fill-opacity="{tw.uniform(0.6, 1):.2f}"')

    # ---- the near lawn and the hotel hill's edge, with an Araucaria (ref-4) and a Caribbean pine as frame
    ld = smooth_path([(-10, 860), (300, 846), (700, 860), (1100, 872), (1400, 862), (1620, 850)], close=False) + \
        f" L1620,{H + 10} L-10,{H + 10} Z"
    s.p(ld, c["lawn"])
    s.p(smooth_path([(-10, 930), (400, 922), (900, 948), (1300, 940), (1620, 930)], close=False) +
        f" L1620,{H + 10} L-10,{H + 10} Z", c["lawn2"])
    # the pale road winding up the hotel hill (ref-2), breaking the near lawn
    road = [(520, H + 10), (620, 990), (760, 950), (920, 922), (1120, 906), (1330, 896), (1620, 884)]
    low = [(x_ + 10 + (y_ - 880) * 0.9, y_ + 5 + (y_ - 880) * 0.12) for x_, y_ in road]
    s.p(smooth_path(road + low[::-1]), c["road"])
    # a few nearer houses on the hotel hill at the small Araucaria's distance (~5 px/m: a 6 m house is ~30 px)
    for (hx, hyb, hw_, hh, ri, wi) in [(520, 884, 56, 26, 0, 0), (590, 888, 44, 22, 2, 1), (980, 896, 62, 30, 1, 3)]:
        s.rect(hx, hyb - hh, hw_, hh, c["wall"][wi])
        s.p(path([(hx - 5, hyb - hh + 1), (hx + hw_ * 0.5, hyb - hh - hw_ * 0.3), (hx + hw_ + 5, hyb - hh + 1)]),
            c["roof"][ri])
        for k in range(2):
            wx = hx + hw_ * (0.22 + 0.4 * k)
            lit = c["lamp"] if c["lamp"] else c["trunk"]
            s.rect(wx, hyb - hh * 0.65, 6, 7, lit)

    def araucaria(x, yb, h):
        """Norfolk/Cook pine (ref-4): a straight trunk with flat tiers of branch pads, gaps between tiers, pad
        tips turned up; the tiers shorten to a narrow spire."""
        s.rect(x - h * 0.012 - 1.5, yb - h, h * 0.024 + 3, h, c["trunk"])
        n = 10
        for j in range(n):
            t = j / (n - 1)
            yy = yb - h * (0.16 + 0.8 * t)
            w = h * 0.19 * (1 - t) ** 0.85 + h * 0.025
            th = h * 0.032 + 3
            for sd in (-1, 1):
                tip = (x + sd * w, yy - th * 0.5)
                s.p(f"M{x:.1f},{yy - th * 0.3:.1f} Q{x + sd * w * 0.5:.1f},{yy - th * 0.1:.1f} {tip[0]:.1f},{tip[1]:.1f} "
                    f"Q{x + sd * w * 0.9:.1f},{yy + th * 0.7:.1f} {x + sd * w * 0.55:.1f},{yy + th * 0.9:.1f} "
                    f"Q{x + sd * w * 0.25:.1f},{yy + th * 1.1:.1f} {x:.1f},{yy + th:.1f} Z", c["tree"])
        s.p(path([(x - h * 0.02, yb - h * 0.95), (x, yb - h - h * 0.06), (x + h * 0.02, yb - h * 0.95)]), c["tree"])

    araucaria(1450, 960, 330)
    araucaria(1330, 905, 150)       # a second, farther one, smaller by its distance
    # a Caribbean pine on the left: open, irregular crown of a few dark clumps on a leaning trunk
    px, pyb = 150, 975
    s.p(path([(px - 6, pyb), (px + 8, pyb - 260), (px + 14, pyb - 260), (px + 6, pyb)]), c["trunk"])
    pg = random.Random(77)
    for (dx, dy, r) in [(10, -270, 46), (-30, -230, 40), (50, -220, 36), (0, -190, 30), (-50, -175, 26), (46, -160, 24)]:
        cxp, cyp = px + dx, pyb + dy
        pts = []
        for k in range(10):
            a = math.pi * 2 * k / 10
            rr_ = r * pg.uniform(0.75, 1.1)
            pts.append((cxp + math.cos(a) * rr_ * 1.25, cyp + math.sin(a) * rr_ * 0.6))
        s.p(smooth_path(pts), c["tree2"])
        s.p(smooth_path([(x_, y_ + r * 0.25) for x_, y_ in pts[1:6]] + [(cxp, cyp + r * 0.2)]), c["tree"])
    return s.text()


if __name__ == "__main__":
    t = render_all(build, "kinabalu", "dawn")
    print("mean s", sum(t) / len(t))
