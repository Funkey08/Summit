"""Half Dome from Glacier Point, as a golden-age travel poster.

Run: nice uv run --with numpy --with pillow --with skia-python python half_dome.py
References: references/half-dome/notes.md; ref-1 (the classic view: the sheer face seen nearly edge-on on the
left, the rounded crown, the long shoulder falling right, Clouds Rest behind-left, Tenaya Canyon dark below),
ref-2 (the overlook railing), ref-3 (granite apron, manzanita mats, Jeffrey pines).
The outline is drawn from ref-1 rather than the data ridge: the data's 1600x900 frame leans the face and puts
the crown in a sharp corner (notes.md, fault 1), which is exactly what must not show.
"""
import math
import random
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from poster import (Svg, path, smooth_path, stars, render_all, cloud_mass)

PAL = {
    "noon": dict(
        sky=[(0, "#245ca8"), (0.55, "#6fa6da"), (1, "#d6e6ee")],
        far="#c3cde0", far2="#a9b5cc", far_snow="#f3f5fa", cr="#c9cdd6", cr_shade="#a3a9b8",
        crown="#e2dfd6", crown2="#cfccc4", face="#8d909c", streak="#5f6372", massif="#a7a8ad", massif2="#93949c",
        forest="#3e5b42", forest2="#2e4734", canyon="#2b4232", canyon2="#22362a",
        wall="#b3b1ab", wall2="#8f9092", fg="#c4bcae", fg2="#a59c8e", fg3="#857c70", rail="#6b4a32",
        manz="#56703c", manz2="#405a30", trunk="#9a5434", needles="#2f4b30", needles2="#3f6038",
        cloud="#fcfbf6", cloud_under="#cfd8e8", lamp=None, light="right"),
    "night": dict(
        sky=[(0, "#070a26"), (0.6, "#1a1d55"), (1, "#3a3a7a")],
        far="#3e4282", far2="#33366f", far_snow="#8a90c8", cr="#4a4f8e", cr_shade="#3a3e7a",
        crown="#5c62a0", crown2="#4d5292", face="#8086c0", streak="#4a4f8a", massif="#3c4084", massif2="#30346f",
        forest="#151a40", forest2="#10143a", canyon="#0e1234", canyon2="#0a0d2a",
        wall="#5a5f9e", wall2="#464b88", fg="#2c2c5a", fg2="#24244e", fg3="#1b1b40", rail="#0e0e26",
        manz="#15183c", manz2="#101332", trunk="#1a1430", needles="#0d1030", needles2="#14183c",
        cloud="#4c5090", cloud_under="#343872", lamp="#ffd36e", light="left"),
    "dusk": dict(
        sky=[(0, "#2c3482"), (0.45, "#7a5ea2"), (0.8, "#e79a86"), (1, "#f7c98e")],
        far="#9c86b4", far2="#806ea2", far_snow="#f6c8c0", cr="#c98f9a", cr_shade="#93709a",
        crown="#f6c094", crown2="#e3a684", face="#d98466", streak="#9c5650", massif="#8e6c8c", massif2="#6e5478",
        forest="#3a3a58", forest2="#2e2e4c", canyon="#262848", canyon2="#1e2040",
        wall="#c8909a", wall2="#9e7290", fg="#a8786e", fg2="#8a5e5c", fg3="#6a4652", rail="#3a2430",
        manz="#4a4a52", manz2="#3a3a46", trunk="#7a3a2e", needles="#2c2c3e", needles2="#3c3a4a",
        cloud="#ffd8b6", cloud_under="#c890a4", lamp=None, light="left"),
}

# Half Dome's outline (design px, 1600 wide): the face foot, the near-vertical face, the rounded crown,
# the convex back falling to the shoulder, then the Sub Dome shoulder running out to the right edge.
FACE_FOOT = (836, 420)
# c4: the face leans back (ref-1) and is short against a broad rounded crown (dome width ~1.8x the face height),
# highest just behind the face; below the face the NW buttress falls away at ~45 degrees (ref-1), not a sheer drop
OUTLINE = [(690, 660), (740, 572), (790, 490), (836, 420), (866, 350), (892, 290), (914, 254), (946, 234), (1000, 228),
           (1052, 234), (1098, 254), (1136, 290), (1162, 340), (1178, 398), (1212, 424), (1266, 438), (1350, 454),
           (1460, 476), (1610, 508)]
SHOULDER = 13


def build(mode, W, H):
    c = PAL[mode]
    s = Svg(W, H)
    s.rect(0, 0, W, H, s.vgrad(c["sky"], 0, 560))
    if mode == "night":
        moon = (360, 150)
        stars(s, random.Random(19), 260, 520, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70)
        s.circle(*moon, 120, s.rgrad([(0, "#c9c3ef", 0.35), (1, "#c9c3ef", 0)], *moon, 120))
        s.circle(*moon, 44, "#fbf3d6")

    # ---- far: the High Sierra, pale granite ridges with summer snow patches (ref-1, ref-4)
    fr = random.Random(3)
    far = [(-10, 500)]
    x = -10
    while x < 1620:
        x += fr.uniform(40, 90)
        far.append((x, 470 + 22 * math.sin(x / 170.0) + fr.uniform(-10, 10)))
    s.p(path(far + [(1620, H + 10), (-10, H + 10)]), c["far"])
    for (x0, w, y) in [(1250, 70, 478), (1390, 40, 470), (1500, 55, 486), (60, 50, 492)]:
        s.p(path([(x0, y + 6), (x0 + w * 0.3, y - 2), (x0 + w * 0.6, y + 1), (x0 + w, y + 8), (x0 + w * 0.5, y + 12)]),
            c["far_snow"], 'fill-opacity="0.8"')
    # summer cumulus building low over the high country, behind the dome's shoulder (notes: not overhead)
    cloud_mass(s, 1420, 458, 330, 54, 31, c["cloud"], c["cloud_under"], light=1 if c["light"] == "right" else -1)
    s.p(path([(1000, 520), (1250, 490), (1610, 500), (1610, H + 10), (1000, H + 10)]), c["far2"])

    # ---- Clouds Rest: a long pale granite ridge rising from the left, peaking behind-left of the dome
    crp = [(-10, 590), (200, 556), (420, 510), (600, 462), (700, 430), (752, 420), (800, 430), (870, 456), (960, 490)]
    s.p(smooth_path(crp, close=False) + f" L960,{H + 10} L-10,{H + 10} Z", c["cr"])
    s.p(path([(752, 420), (800, 430), (870, 456), (960, 490), (960, H + 10), (700, H + 10), (735, 540)]), c["cr_shade"])
    # slab bands on Clouds Rest (exfoliation sheets): long tapering pale-shade strokes of different length
    for (x0, y0, x1, y1, w) in [(330, 548, 640, 474, 5), (250, 590, 520, 540, 4)]:
        s.p(path([(x0, y0), (x1, y1), (x1 - 30, y1 + w + 2), (x0 + 20, y0 + w * 0.6)]), c["cr_shade"], 'fill-opacity="0.6"')
    # Clouds Rest's wooded lower flank, a darker band of conifers under its slabs
    cf = random.Random(61)
    cband = []
    x = -10.0
    while x < 960:
        yb = 640 - (x / 960) * 40 + 14 * math.sin(x / 90.0)
        step = cf.uniform(5, 11)
        cband.append((x, yb - cf.uniform(0, 3)))
        cband.append((x + step * 0.5, yb - cf.uniform(4, 13)))
        x += step
    s.p(path(cband + [(960, H + 10), (-10, H + 10)]), c["forest"])

    # ---- Half Dome
    dome = smooth_path(OUTLINE, close=False) + f" L1610,{H + 10} L560,{H + 10} L620,820 Z"
    s.p(dome, c["massif"])
    dc = s.clip(dome)
    s.add(f'<g clip-path="url(#{dc})">')
    # the crown and back: light rounded granite with concentric exfoliation arcs, ending on the wooded ledge
    # that runs diagonally from the face up to the shoulder (ref-1)
    ledge = [(1178, 398), (1140, 420), (1060, 446), (980, 466), (900, 480), (836, 486)]
    crown = smooth_path(OUTLINE[3:SHOULDER + 1], close=False) + " " + " ".join(f"L{x},{y}" for x, y in ledge) + " Z"
    s.p(crown, c["crown"])
    cc = s.clip(crown)
    s.add(f'<g clip-path="url(#{cc})">')
    # c4: no concentric arcs (lead review); one flat half-tone plane where the back turns away from the light,
    # its edge a long gentle curve parallel to the outline
    s.p(smooth_path([(1080, 236), (1112, 272), (1134, 318), (1146, 372), (1140, 430), (1220, 430), (1220, 200)],
                    close=True), c["crown2"])
    s.add("</g>")
    # the shoulder (Sub Dome) side in shade/half-light
    s.p(path([(1178, 398), (1212, 424), (1266, 438), (1350, 454), (1460, 476), (1610, 508), (1610, H + 10),
              (1060, H + 10), (1080, 640), (1130, 476)]), c["massif2"])
    fo = random.Random(8)

    def grove(x0, y0, x1, y1, depth, seed):
        """A conifer grove on a ledge: a serrated top of spire tips of varied height, a soft lower edge."""
        g = random.Random(seed)
        top = []
        x = x0
        while x < x1:
            t = (x - x0) / (x1 - x0)
            y = y0 + (y1 - y0) * t
            env = math.sin(math.pi * t) ** 0.4
            step = g.uniform(5, 13)
            top.append((x, y - g.uniform(0, 3) * env))
            top.append((x + step * 0.5, y - g.uniform(4, 17) * env - 1))
            x += step
        top.append((x1, y1))
        n = 8
        bot = []
        for j in range(n, -1, -2):
            t = j / n
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t + depth * math.sin(math.pi * t) ** 0.6 * g.uniform(0.7, 1.1)
            bot.append((x, y))
        s.p(path(top + bot), c["forest"])
    # trees along the crown's ledge (hides nothing: the ledge is a real wooded band)
    grove(842, 488, 1180, 404, 22, 1)
    for k, (x0, y0, x1, y1, d) in enumerate([(1200, 470, 1420, 500, 26), (1100, 560, 1330, 545, 30),
                                             (1380, 600, 1600, 580, 34), (1150, 680, 1450, 660, 36),
                                             (1470, 720, 1610, 700, 30), (1080, 780, 1300, 790, 40)]):
        grove(x0, y0, x1, y1, d, 10 + k)
    # the sheer north-west face: one narrow darker plane seen nearly edge-on, a few long water streaks of
    # different width and length (not a comb)
    # c4: the sheer north-west face as a BROAD plane (ref-1: about 40% of the dome's width at the top, widening
    # downward into the wall), leaning back with the outline; drawn past the outline and clipped by the dome
    face = [(700, 700), (740, 572), (790, 490), (836, 420), (866, 350), (892, 290), (906, 240), (926, 180), (1004, 180),
            (1010, 250), (1010, 320), (998, 392), (972, 448), (930, 486), (870, 500), (800, 520)]
    s.p(smooth_path(face[8:], close=False) + " " + " ".join(f"L{x},{y}" for x, y in face[:8]) + " Z", c["face"])
    # a few long water streaks following the lean, of different width and length (not a comb)
    for (x0, y0, ln, w) in [(930, 262, 200, 6.0), (958, 250, 220, 3.0), (982, 290, 150, 8.0), (900, 320, 140, 2.6)]:
        lean = 0.32 * ln
        s.p(path([(x0 - w / 2, y0), (x0 + w / 2, y0), (x0 + w * 0.3 - lean, y0 + ln), (x0 - w * 0.3 - lean, y0 + ln * 0.97)]),
            c["streak"], 'fill-opacity="0.7"')
    # the buttress below the face: its shaded west side drops into Tenaya Canyon, groves on its ledges
    s.p(smooth_path([(690, 662), (760, 555), (830, 506), (900, 500), (916, 556), (884, 660), (824, 780), (770, 900)],
                    close=False) + f" L740,{H + 10} L560,{H + 10} L620,820 Z", c["massif2"])
    grove(700, 720, 860, 650, 28, 30)
    grove(620, 860, 820, 790, 36, 31)
    if c["lamp"]:
        # night: a line of headlamps climbing the cables on the east shoulder (the hikers' route)
        st = random.Random(5)
        for k in range(6):
            t = k / 5
            x = 1166 - 34 * t + st.uniform(-2, 2)
            y = 386 - 84 * t
            s.circle(x, y, 9, s.rgrad([(0, c["lamp"], 0.4), (1, c["lamp"], 0)], x, y, 9))
            s.circle(x, y, 2.4, c["lamp"])
    s.add("</g>")

    # the forested lower slopes: one dark band of conifer spires across the middle distance, so the scene
    # goes from pale far granite to a dark base (value structure), as the wooded canyon walls in ref-1
    fb = random.Random(52)
    band = []
    x = -10.0
    while x < 1620:
        base_y = 840 - 70 * math.exp(-((x - 560) / 260) ** 2) + 30 * (x > 1100) * min(1.0, (x - 1100) / 300)
        step = fb.uniform(5, 12)
        band.append((x, base_y - fb.uniform(0, 4)))
        band.append((x + step * 0.5, base_y - fb.uniform(5, 18)))
        x += step
    s.p(path(band + [(1620, H + 10), (-10, H + 10)]), c["forest2"])

    # ---- the left wall (Washington Column / North Dome side), lower and darker than the dome so the dome
    # stays the focus, and the dark gulf of Tenaya Canyon
    lw = [(-10, 680), (90, 664), (180, 670), (270, 694), (350, 734), (420, 792), (480, 860), (520, 930), (540, H + 10)]
    s.p(smooth_path(lw, close=False) + f" L-10,{H + 10} Z", c["wall2"])
    lc = s.clip(smooth_path(lw, close=False) + f" L-10,{H + 10} Z")
    s.add(f'<g clip-path="url(#{lc})">')
    s.p(path([(-10, 680), (90, 664), (180, 670), (220, 690), (130, 740), (40, 770), (-10, 776)]), c["wall"])
    s.p(smooth_path([(-10, 880), (120, 850), (260, 866), (380, 900), (470, 955), (520, H + 10)], close=False)
        + f" L-10,{H + 10} Z", c["forest2"])
    s.add("</g>")
    grove(-10, 800, 200, 770, 36, 40)
    grove(230, 850, 420, 820, 30, 41)
    # (Tenaya Canyon's floor is the dark forest band above; no separate wedge)

    # ---- near: Glacier Point's granite apron, the railing, manzanita mats and one Jeffrey pine
    gp = [(820, H + 10), (900, 930), (1010, 880), (1150, 856), (1320, 846), (1480, 850), (1610, 860)]
    s.p(smooth_path(gp, close=False) + f" L1610,{H + 10} Z", c["fg"])
    gc = s.clip(smooth_path(gp, close=False) + f" L1610,{H + 10} Z")
    s.add(f'<g clip-path="url(#{gc})">')
    for (pts, col) in [([(860, H + 10), (960, 950), (1100, 905), (1300, 890), (1610, 900), (1610, H + 10)], "fg2"),
                       ([(900, H + 10), (1050, 980), (1250, 950), (1610, 955), (1610, H + 10)], "fg3")]:
        s.p(smooth_path(pts[:-1], close=False) + f" L{pts[-1][0]},{pts[-1][1]} Z", c[col])
    s.add("</g>")
    # railing (about 1 m: ~26 px at this distance) along the lip
    rx0, rx1 = 960, 1600
    def lip_y(x):
        return 905 - (x - 960) * 0.09 if x < 1150 else 862 - (x - 1150) * 0.012
    s.add(f'<path d="M{rx0},{lip_y(rx0) - 26:.1f} ' + " ".join(f"L{x},{lip_y(x) - 26:.1f}" for x in range(rx0, rx1 + 1, 40))
          + f'" stroke="{c["rail"]}" stroke-width="3.2" fill="none"/>')
    s.add(f'<path d="M{rx0},{lip_y(rx0) - 13:.1f} ' + " ".join(f"L{x},{lip_y(x) - 13:.1f}" for x in range(rx0, rx1 + 1, 40))
          + f'" stroke="{c["rail"]}" stroke-width="2.2" fill="none"/>')
    for x in range(rx0, rx1 + 1, 80):
        s.rect(x - 1.8, lip_y(x) - 27, 3.6, 29, c["rail"])
    # manzanita mats: low rounded clumps of different size on the gravel (knee to waist high)
    mz = random.Random(14)
    for (x, w) in [(1000, 70), (1090, 46), (1240, 90), (1390, 60), (1540, 80), (930, 40)]:
        y = lip_y(x) + mz.uniform(14, 40)
        h = w * 0.32
        s.p(smooth_path([(x - w / 2, y), (x - w * 0.35, y - h * 0.8), (x - w * 0.05, y - h), (x + w * 0.3, y - h * 0.85),
                         (x + w / 2, y)]), c["manz2"])
        s.p(smooth_path([(x - w * 0.4, y - h * 0.4), (x - w * 0.3, y - h * 0.85), (x, y - h * 0.95), (x + w * 0.2, y - h * 0.7),
                         (x + w * 0.05, y - h * 0.45)]), c["manz"])
    # a Jeffrey pine near the right edge (c6: moved in so the frame edge cuts no branch): straight orange-plated
    # trunk, open crown of needle tufts; sized to frame the view without filling the corner
    tx, tb = 1470, lip_y(1470) + 6
    th_ = 330
    s.p(path([(tx - 9, tb), (tx - 5, tb - th_), (tx + 3, tb - th_), (tx + 9, tb)]), c["trunk"])
    tr = random.Random(23)
    for k in range(9):
        t = k / 8
        y = tb - th_ * (0.42 + 0.58 * t)
        side = -1 if k % 2 == 0 else 1
        ln = (70 - 40 * t) * tr.uniform(0.8, 1.2)
        bx = tx + side * ln
        s.add(f'<path d="M{tx},{y + 6:.1f} Q{tx + side * ln * 0.5:.1f},{y:.1f} {bx:.1f},{y - 6:.1f}" stroke="{c["trunk"]}" '
              f'stroke-width="3" fill="none"/>')
        for (dx, dy, rw, rh, col) in [(0, -6, 28 - 10 * t, 18 - 5 * t, "needles"), (side * 8, -12, 19 - 7 * t, 12, "needles2")]:
            cx_, cy_ = bx + dx, y + dy
            s.p(smooth_path([(cx_ - rw, cy_ + rh * 0.3), (cx_ - rw * 0.6, cy_ - rh * 0.6), (cx_, cy_ - rh),
                             (cx_ + rw * 0.6, cy_ - rh * 0.7), (cx_ + rw, cy_ + rh * 0.2), (cx_, cy_ + rh * 0.5)]), c[col])
    s.p(smooth_path([(tx - 26, tb - th_ + 4), (tx - 12, tb - th_ - 14), (tx + 6, tb - th_ - 18), (tx + 24, tb - th_ + 2),
                     (tx, tb - th_ + 12)]), c["needles"])
    return s.text()


if __name__ == "__main__":
    t = render_all(build, "half-dome", "dusk")
    print("mean s", sum(t) / len(t))
