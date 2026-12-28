"""Mount Kenya from the upper Mackinder Valley, as a golden-age travel poster.

Run: nice uv run --with numpy --with pillow --with skia-python python mount_kenya.py
References: references/mount-kenya/notes.md; ref-2/ref-3 (Batian and Nelion as one tall block of dark columnar rock
split by a notch, smaller spikes (Point John, Point Peter) left of them, Lenana a lower rock pyramid at the left end,
pale scree fans below, thin ice only in the couloirs; a moorland bench of olive-brown tussock below), ref-4 (the
flat valley floor with groundsel groves), ref-5 (a giant groundsel: thick shaggy trunk, stout arms, big cabbage
rosettes), ref-6 (Shipton's Camp: a low bunkhouse with a green iron roof).
The peaks are drawn by hand from ref-2/ref-3 (the data's near layer merges Batian into the valley wall); Lenana
stays left of Batian and lower (data: 10 deg vs 15 deg above the horizon).
"""
import math
import random
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from poster import (Svg, path, smooth_path, stars, render_all, cloud_mass)

PAL = {
    "noon": dict(
        sky=[(0, "#2a5ca8"), (0.6, "#6fa2d4"), (1, "#d2e2ea")],
        far="#8c8a8e", rock="#5a4c50", rock_lit="#9a7a62", col="#463a40", ice="#f2f2ee", scree="#b9ab96",
        scree2="#9c8e7c", bench="#6a5c3a", bench2="#54482e", wall="#5e5232", wall2="#4a4028", floor="#c4b080",
        floor2="#a8945e", stream="#bcd2e0", trunk="#7a6a5a", skirt="#5e5046", ros="#4e7a32", ros2="#6a9a3e",
        roof="#3e6a4a", hut="#c8bca8", tent1="#d8962e", tent2="#3a6a9a", mist="#f2f0ea", mist2="#c8ccd6",
        lob="#8a9a7a", lamp=None, light="left", moon=None),
    "night": dict(
        sky=[(0, "#070a28"), (0.6, "#1b1e58"), (1, "#3a3c7c")],
        far="#2c2e60", rock="#2a2a58", rock_lit="#6a6eaa", col="#1e1e48", ice="#c8d0f2", scree="#4a4c84",
        scree2="#3a3c72", bench="#1c1c40", bench2="#16163a", wall="#1a1a3c", wall2="#141434", floor="#3a3a6a",
        floor2="#2c2c58", stream="#8a90c8", trunk="#1e1c3a", skirt="#18162e", ros="#1c2244", ros2="#2a3258",
        roof="#1e2446", hut="#3c3c6a", tent1="#3a2e40", tent2="#1e2448", mist="#7a80b8", mist2="#585e96",
        lob="#2a2e54", lamp="#ffcf6a", light="left", moon=(1375, 125)),  # eve c4: app (1100, 100)
    "dawn": dict(
        sky=[(0, "#2c3482"), (0.45, "#7c5ea2"), (0.8, "#eaa08a"), (1, "#f8cc90")],
        far="#7a6a8e", rock="#6a4656", rock_lit="#e2905e", col="#523644", ice="#ffd8c4", scree="#b88e86",
        scree2="#94707a", bench="#4e3e44", bench2="#3e323a", wall="#463a3c", wall2="#382e34", floor="#a88a74",
        floor2="#8a6e62", stream="#f2c0a0", trunk="#5a4448", skirt="#463840", ros="#4a5a3a", ros2="#5e6e40",
        roof="#3a4a42", hut="#b89a8a", tent1="#d8862e", tent2="#3a5a8a", mist="#ffd8c0", mist2="#c890a6",
        lob="#6a6a5a", lamp=None, light="left", moon=None),
}

# hand-drawn skyline of the central peaks (design px, 1600 wide), from ref-2/ref-3: Lenana's pyramid at the left,
# Point Thomson/John/Peter spikes, the tall Batian-Nelion block with the Gate of the Mists notch, then the
# jagged right shoulder falling to the scree
PEAKS = [(-10, 590), (120, 576), (220, 556), (300, 520), (420, 452), (500, 398), (548, 352), (566, 322), (580, 318), (600, 340), (640, 372), (690, 350),
         (712, 300), (728, 296), (746, 330), (780, 312), (800, 268), (818, 262), (838, 300), (870, 250), (900, 196),
         (930, 162), (950, 144), (966, 160), (982, 204), (996, 212), (1008, 192), (1022, 150), (1040, 130), (1062, 142),
         (1086, 176), (1104, 214), (1128, 230), (1150, 262), (1176, 252), (1200, 290), (1240, 316), (1270, 300),
         (1300, 340), (1360, 380), (1440, 430), (1530, 480), (1610, 510)]


def build(mode, W, H):
    c = PAL[mode]
    s = Svg(W, H)
    s.rect(0, 0, W, H, s.vgrad(c["sky"], 0, 640))
    if c["moon"]:
        moon = c["moon"]
        stars(s, random.Random(41), 240, 420, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70)
        __import__("galib").glow(s, *moon, 120, "#c9c3ef", 0.35)
        __import__("galib").moon(s, {"moon": "#fbf3d6"}, *moon, r=38, phase=0.28, tilt=-85)  # G-s1 c5: the equatorial 'boat' crescent, horns up (set stamp)

    # ---- far: the left valley wall's distant end, low and pale
    s.p(smooth_path([(-10, 520), (120, 470), (260, 486), (360, 520), (480, 560)], close=False)
        + f" L480,{H + 10} L-10,{H + 10} Z", c["far"])

    # ---- the central peaks: dark columnar rock in shade, lit edges on the light side, ice in the couloirs
    pk = path(PEAKS + [(1610, 640), (-10, 640)])
    s.p(pk, c["rock"])
    pc = s.clip(pk)
    s.add(f'<g clip-path="url(#{pc})">')
    # lit planes: the left (sunward) face of each spire as a tall tapering wedge from the crest (hard terminator,
    # no flat bottoms)
    for (ax, ay, bx, by, tip_x, tip_y, back) in [(566, 322, 590, 326, 560, 470, 70),
                                                 (712, 300, 728, 296, 700, 430, 40),
                                                 (800, 268, 818, 262, 790, 400, 36),
                                                 (930, 162, 952, 150, 912, 470, 70),
                                                 (1020, 150, 1040, 136, 1010, 320, 24),
                                                 (1176, 252, 1182, 256, 1160, 400, 30)]:
        s.p(path([(ax - back, ay + back * 1.2), (ax, ay), (bx, by), (tip_x, tip_y)]), c["rock_lit"])
    # organ-pipe columns: long vertical dark strips of varied width and length on the big block (not a comb)
    cr = random.Random(7)
    x = 880.0
    while x < 1240:
        top = 150 + abs(x - 1030) * 0.55 + cr.uniform(10, 40)
        ln = cr.uniform(110, 260)
        w = cr.uniform(5, 16)
        s.p(path([(x, top), (x + w, top + 8), (x + w * 0.8, top + ln), (x + w * 0.1, top + ln * 0.92)]), c["col"])
        x += cr.uniform(18, 42)
    # ice: a few thin couloir streaks and ledge patches (north faces keep their ice in February)
    for (x0, y0, ln, w) in [(996, 196, 150, 7), (1094, 222, 110, 6), (902, 230, 80, 5), (742, 340, 60, 5),
                            (1158, 280, 70, 6)]:
        s.p(path([(x0 - w / 2, y0), (x0 + w / 2, y0), (x0 + w * 0.25 + 4, y0 + ln), (x0 - w * 0.25 + 4, y0 + ln * 0.9)]),
            c["ice"])
    s.add("</g>")
    # a pale scree apron along the foot of the peaks, with tongues reaching up into the gullies (ref-2/ref-3)
    ap = [(160, 620), (260, 566), (380, 522), (470, 508), (560, 500), (606, 470), (626, 440), (640, 452), (668, 496), (760, 502),
          (880, 490), (916, 456), (932, 428), (948, 446), (972, 488), (1060, 496), (1140, 480), (1160, 450), (1176, 420),
          (1190, 440), (1212, 482), (1300, 502), (1420, 532), (1560, 560), (1600, 620)]
    s.p(path(ap), c["scree"])

    # c15: the flat beige strip -> broad talus cones under the three main couloirs (ref-2: smooth gentle cones,
    # a soft lit/shade split, rounded tops that run up into the gully); shade only one value step down
    def mix(a, b, t):
        pa = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
        pb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
        return "#" + "".join(f"{int(round(x + (y - x) * t)):02x}" for x, y in zip(pa, pb))
    apc = s.clip(path(ap))
    s.add(f'<g clip-path="url(#{apc})">')
    cone_sh = mix(c["scree"], c["scree2"], 0.55)
    for (ax, ay, half, foot_) in [(632, 446, 230, 600), (936, 434, 250, 600), (1180, 426, 200, 600)]:
        # shade half (right: the light falls from the left), with a rounded crown and a gently curved flank
        sh = [(ax - 4, ay + 6), (ax + 6, ay + 2), (ax + 18, ay + 14), (ax + half * 0.45, ay + (foot_ - ay) * 0.55),
              (ax + half, foot_), (ax + half * 0.06, foot_ + 4), (ax + 2, ay + (foot_ - ay) * 0.5)]
        s.p(smooth_path(sh), cone_sh)
    s.add("</g>")
    # lower apron in shadow; its top edge dips under each cone (the cones' toes push the lit scree down)
    s.p(smooth_path([(380, 566), (470, 548), (560, 556), (640, 574), (760, 548), (860, 558), (944, 578), (1060, 550),
                     (1130, 560), (1192, 576), (1300, 552), (1420, 566), (1420, 620), (380, 620)]),
        c["scree2"])
    # (mist lens dropped: it read as a floating strip)

    # ---- the moorland bench under the peaks: olive-brown tussock with dark rock bands and groundsel dots
    bench = [(-10, 600), (200, 586), (420, 590), (640, 572), (860, 582), (1080, 570), (1300, 586), (1610, 560)]
    bd = smooth_path(bench, close=False) + f" L1610,{H + 10} L-10,{H + 10} Z"
    s.p(bd, c["bench"])
    bc = s.clip(bd)
    s.add(f'<g clip-path="url(#{bc})">')
    for (x0, y0, x1, y1, t) in [(100, 628, 520, 612, 8), (640, 610, 1100, 604, 6), (900, 640, 1500, 626, 9)]:
        s.p(path([(x0, y0), (x1, y1), (x1 - 20, y1 + t), (x0 + 30, y0 + t * 0.7)]), c["bench2"])
    gd = random.Random(3)
    # G-s1 c4 (balance-c3: a stipple of dots unlike the set's flat masses): the bench's texture as a few loose
    # groups of tussock clumps and young groundsel knots (each a low mound with a lit top), not a pin-cushion
    def clump(x, y, w, base, lit):
        s.p(smooth_path([(x - w, y), (x - w * 0.6, y - w * 0.45), (x, y - w * 0.58), (x + w * 0.55, y - w * 0.42), (x + w, y)]), base)
        s.p(smooth_path([(x - w * 0.55, y - w * 0.4), (x, y - w * 0.56), (x + w * 0.5, y - w * 0.4), (x, y - w * 0.3)]), lit)
    for gx in (120, 380, 700, 980, 1240, 1480):
        gy = gd.uniform(612, 670)
        for _ in range(gd.randint(3, 5)):
            clump(gx + gd.uniform(-60, 60), gy + gd.uniform(-10, 14), gd.uniform(7, 11), c["bench2"], c["wall"])
    s.add("</g>")

    # ---- the right valley wall: a nearer moorland slope rising to the frame edge (lower than the peaks)
    rw = [(1060, 720), (1220, 640), (1360, 560), (1480, 500), (1610, 452)]
    s.p(smooth_path(rw, close=False) + f" L1610,{H + 10} L1060,{H + 10} Z", c["wall"])
    rcl = s.clip(smooth_path(rw, close=False) + f" L1610,{H + 10} L1060,{H + 10} Z")
    s.add(f'<g clip-path="url(#{rcl})">')
    for (x0, y0, x1, y1) in [(1300, 610, 1610, 520), (1200, 700, 1610, 610)]:
        s.p(path([(x0, y0), (x1, y1), (x1, y1 + 12), (x0 + 20, y0 + 8)]), c["wall2"])
    for gx, gy in ((1200, 640), (1330, 590), (1460, 540), (1380, 700), (1540, 650)):
        for _ in range(gd.randint(2, 4)):
            clump(gx + gd.uniform(-40, 40), gy + gd.uniform(-12, 12), gd.uniform(10, 15), c["wall2"], c["bench"])
    s.add("</g>")

    # ---- the valley floor: pale tussock, a winding stream, Shipton's Camp at the valley head
    fl = [(-10, 690), (300, 680), (600, 686), (900, 700), (1100, 730), (1300, 790), (1610, 860)]
    s.p(smooth_path(fl, close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["floor"])
    s.p(smooth_path([(-10, 800), (400, 790), (800, 820), (1200, 880), (1610, 940)], close=False)
        + f" L1610,{H + 10} L-10,{H + 10} Z", c["floor2"])
    st = [(560, 690), (600, 710), (540, 740), (620, 790), (520, 860), (640, 960), (560, H + 10)]
    s.add(f'<path d="{smooth_path(st, close=False)}" stroke="{c["stream"]}" stroke-width="5" fill="none"/>')
    # Shipton's Camp: a low bunkhouse (4.5 m) and tents, scaled with the groundsels at the same depth
    hx, hy = 350, 690
    # G-s1 c4: Shipton's bunkhouse at the poster scale of its groundsels (stone walls with a shade end, the green
    # corrugated roof as two planes, a door), the climbers' tents larger and in their real colours
    s.rect(hx, hy - 16, 92, 16, c["hut"])
    s.rect(hx + 66, hy - 16, 26, 16, c["scree2"])
    s.p(path([(hx - 5, hy - 15), (hx + 10, hy - 27), (hx + 80, hy - 27), (hx + 97, hy - 15)]), c["roof"])
    s.p(path([(hx + 62, hy - 15), (hx + 72, hy - 27), (hx + 80, hy - 27), (hx + 97, hy - 15)]), c["col"])
    s.rect(hx + 72, hy - 11, 7, 11, c["col"] if not c["lamp"] else c["lamp"])
    if c["lamp"]:
        for wx in (hx + 12, hx + 30, hx + 48):
            s.rect(wx, hy - 11, 6, 5, c["lamp"])
    for (tx, col, tw) in [(470, "tent1", 11), (494, "tent2", 10), (318, "tent1", 11), (520, "tent1", 9)]:
        s.p(f"M{tx - tw},{hy + 1} Q{tx - tw + 1},{hy - tw * 0.95} {tx},{hy - tw} Q{tx + tw - 1},{hy - tw * 0.95} {tx + tw},{hy + 1} Z",
            c[col] if not c["lamp"] or col == "tent2" else "#e8a050")
    # groundsel groves at three depths, each plant drawn from one recipe but sized by distance and age
    gr = random.Random(17)

    def groundsel(x, yb, h, arms):
        """ref-5: a thick trunk in a shaggy skirt of dead leaves, a few stout arms, each crowned by a big cabbage
        rosette of long pointed leaves fanning up and out (a half-dome of spikes, not a flat star)."""
        tw = h * (0.075 if arms == 1 else 0.1)
        sk = []  # shaggy skirt: a ragged outline of many small hanging tufts of dead leaves
        n = 12
        for j in range(n + 1):
            t = j / n
            sk.append((x - tw * (1.1 - 0.25 * t) - tw * gr.uniform(0.0, 0.22), yb - h * 0.62 * t))
        for j in range(n, -1, -1):
            t = j / n
            sk.append((x + tw * (1.1 - 0.25 * t) + tw * gr.uniform(0.0, 0.22), yb - h * 0.62 * t))
        s.p(smooth_path(sk), c["skirt"])
        tops = []
        if arms == 1:
            tops = [(x, yb - h * 0.64)]
        else:
            for a in range(arms):
                ox = (a - (arms - 1) / 2) * h * 0.24 + gr.uniform(-0.03, 0.03) * h
                oy = h * gr.uniform(0.0, 0.1)
                tops.append((x + ox, yb - h * 0.76 + oy))
                s.add(f'<path d="M{x:.1f},{yb - h * 0.55:.1f} Q{x + ox * 0.3:.1f},{yb - h * 0.72:.1f} {x + ox:.1f},{yb - h * 0.7 + oy:.1f}" '
                      f'stroke="{c["skirt"]}" stroke-width="{tw * 1.3:.1f}" fill="none" stroke-linecap="round"/>')
        for (tx, ty) in tops:
            rr = h * (0.26 if arms == 1 else 0.13) * gr.uniform(0.85, 1.15)
            pts = [(tx - rr * 0.5, ty + rr * 0.3)]
            m = 13
            for k in range(m):
                a = math.pi * (1.0 + 1.0 * k / (m - 1))  # leaves fan from the left over the top to the right
                tipr = rr * (1.0 if k % 2 == 0 else 0.82) * gr.uniform(0.88, 1.1)
                pts.append((tx + tipr * math.cos(a), ty + tipr * math.sin(a) * 0.9))
                a2 = a + math.pi * 0.04
                pts.append((tx + rr * 0.5 * math.cos(a2), ty + rr * 0.5 * math.sin(a2)))
            pts.append((tx + rr * 0.5, ty + rr * 0.3))
            pts.append((tx, ty + rr * 0.42))
            s.p(path(pts), c["ros"])
            s.p(smooth_path([(tx - rr * 0.35, ty), (tx - rr * 0.15, ty - rr * 0.4), (tx + rr * 0.15, ty - rr * 0.42),
                             (tx + rr * 0.35, ty), (tx, ty + rr * 0.12)]), c["ros2"])
    for _ in range(16):  # mid grove beside the camp: young, grown and old plants (c5 lead: vary the size)
        x = gr.uniform(160, 1000)
        if 320 < x < 490:
            continue
        age = gr.random()
        h = gr.uniform(8, 12) if age < 0.3 else (gr.uniform(16, 24) if age < 0.75 else gr.uniform(27, 34))  # hut 4.5 m = 20 px
        groundsel(x, 694 + gr.uniform(0, 10), h, 1 if h < 20 else gr.choice([1, 2, 2, 3]))
    # silver Helichrysum: low pale mounds scattered on the floor (0.5-1 m), sized by distance
    hb = random.Random(29)
    for _ in range(46):  # tussock clumps (0.3-0.6 m): small dark mounds, larger nearer, so the floor reads as ground
        x = hb.uniform(0, 1400)
        y = hb.uniform(712, H)
        if (x > 1000 and y < 700 + (x - 1000) * 0.45) or 480 < x < 700:
            continue
        w = 3 + (y - 700) * 0.06 * hb.uniform(0.7, 1.3)
        s.p(smooth_path([(x - w, y), (x - w * 0.5, y - w * 0.5), (x + w * 0.1, y - w * 0.62), (x + w * 0.6, y - w * 0.4),
                         (x + w, y)]), c["floor2"])
    for _ in range(22):
        x = hb.uniform(250, 1300)
        y = hb.uniform(720, 980)
        if (y > 700 + (x - 1000) * 0.6 and x > 1000) or 480 < x < 700:  # keep off the stream and the right wall
            continue
        w = 6 + (y - 700) * 0.09 * hb.uniform(0.7, 1.3)
        s.p(smooth_path([(x - w, y), (x - w * 0.6, y - w * 0.45), (x, y - w * 0.55), (x + w * 0.6, y - w * 0.4), (x + w, y)]),
            c["lob"])
    for _ in range(10):  # nearer plants along the stream and floor, in two loose groves
        gx = gr.choice([300, 820])
        x = gx + gr.uniform(-140, 140)
        groundsel(x, 760 + gr.uniform(0, 60), gr.uniform(40, 86), gr.choice([1, 2, 2, 3]))
    # Lobelia telekii: blunt furry grey-green columns, widest in the middle (notes fault 8)
    for (x, yb, h) in [(760, 840, 60), (792, 846, 44), (1000, 900, 70)]:
        w = h * 0.16
        s.p(smooth_path([(x - w * 0.6, yb), (x - w, yb - h * 0.5), (x - w * 0.55, yb - h * 0.92), (x, yb - h),
                         (x + w * 0.55, yb - h * 0.92), (x + w, yb - h * 0.5), (x + w * 0.6, yb)]), c["lob"])
    # one big groundsel framing the left edge (ref-5), cut by nothing, its feet in the near tussock
    groundsel(150, H + 30, 400, 1)
    # G-s1 c4: a lobelia stand by the stream (three more blunt furry columns grouped with the first two)
    for (x, yb, h) in [(728, 852, 52), (842, 864, 66), (870, 872, 40)]:
        w = h * 0.16
        s.p(smooth_path([(x - w * 0.6, yb), (x - w, yb - h * 0.5), (x - w * 0.55, yb - h * 0.92), (x, yb - h),
                         (x + w * 0.55, yb - h * 0.92), (x + w, yb - h * 0.5), (x + w * 0.6, yb)]), c["lob"])
    # porters walking up the valley to Shipton's with loads (Sirimon route), poster scale beside the groundsels
    pc_ = [("#c23a2a", "#3a6a9a"), ("#2a5a8a", "#d8962e"), ("#3e6a4a", "#c23a2a")] if not c["lamp"] else \
        [(c["trunk"], c["skirt"])] * 3
    for k, (px, py) in enumerate([(700, 770), (742, 790), (668, 806)]):
        body, load = pc_[k]
        hgt = 38 + (py - 770) * 0.15
        s.p(path([(px - 4, py), (px - 2, py - hgt * 0.45), (px + 2, py - hgt * 0.45), (px + 5, py)]), c["skirt"])
        s.p(path([(px - 5, py - hgt * 0.42), (px - 4, py - hgt * 0.8), (px + 4, py - hgt * 0.8), (px + 5, py - hgt * 0.42)]), body)
        s.circle(px, py - hgt * 0.88, hgt * 0.1, c["skirt"])
        s.rect(px - 7, py - hgt * 1.12, 14, hgt * 0.16, load)  # the load carried high
        if c["lamp"]:
            s.circle(px + 2, py - hgt * 0.92, 1.8, c["lamp"])
    # rock hyrax sunning on a boulder in the near tussock (Mount Kenya's tame hyraxes at the huts)
    bx, by = 1040, 960
    s.p(path([(bx - 70, by + 30), (bx - 58, by - 18), (bx - 20, by - 38), (bx + 34, by - 32), (bx + 66, by - 6), (bx + 74, by + 30)]), c["scree2"])
    s.p(path([(bx - 58, by - 18), (bx - 20, by - 38), (bx + 34, by - 32), (bx + 10, by - 16), (bx - 30, by - 8)]), c["scree"])
    hxr, hyr = bx - 4, by - 34
    s.add(f'<g transform="translate({hxr},{hyr}) scale(1.7) translate({-hxr},{-hyr})">')
    s.p(f"M{hxr - 26},{hyr} Q{hxr - 28},{hyr - 20} {hxr - 6},{hyr - 22} Q{hxr + 10},{hyr - 24} {hxr + 20},{hyr - 14} "
        f"Q{hxr + 28},{hyr - 10} {hxr + 26},{hyr - 2} L{hxr + 22},{hyr + 2} Z", c["trunk"])
    s.p(f"M{hxr - 22},{hyr - 12} Q{hxr - 12},{hyr - 22} {hxr + 6},{hyr - 21} Q{hxr - 6},{hyr - 15} {hxr - 22},{hyr - 10} Z",
        c["scree"] if not c["lamp"] else c["skirt"])
    s.circle(hxr + 19, hyr - 12, 1.8, c["col"])
    s.add("</g>")
    # a nearer groundsel grove right of the stream (grown, old and young plants together), above the calm foot
    for (x, yb, h, a) in [(905, 842, 120, 2), (948, 852, 92, 1), (990, 836, 140, 3), (1024, 856, 70, 1)]:
        groundsel(x, yb, h, a)
    if c["lamp"]:
        # headlamps climbing toward Lenana for the sunrise (from Shipton's, 2-3 am)
        for k in range(6):
            t = k / 5
            x = 470 + 90 * t
            y = 540 - 190 * t
            __import__("galib").glow(s, x, y, 9, c["lamp"], 0.4)
            s.circle(x, y, 2.2, c["lamp"])
    return s.text()


if __name__ == "__main__":
    t = render_all(build, "mount-kenya", "dawn")
    print("mean s", sum(t) / len(t))
