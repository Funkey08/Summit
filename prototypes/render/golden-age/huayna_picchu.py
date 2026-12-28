"""Huayna Picchu from the Guardhouse terraces above Machu Picchu (dry season, June), a golden-age poster (galib).

Run: export GA_OUT=$NIGHT/renders/golden-age; nice uv run --with numpy --with pillow --with skia-python python huayna_picchu.py
References: references/huayna-picchu/notes.md; ref-3 (the skyline: the steep sugarloaf horn with a hooked summit,
a near-vertical grey granite east face and a long ridge falling right, Huchuy Picchu's small dark cone front-left,
the citadel's grey maze on the saddle with the green Main Plaza, terraces down both sides, the Urubamba gorge and
river far below on the left, steep blue ridges behind), ref-1/ref-2 (the Guardhouse with its tall hipped ichu
thatch on the right, the curving terrace walls, cloud forest canopy, broken cumulus), ref-6 (cloud from the gorge).
Culture (_culture/notes.md): roofless granite houses with steep gables and trapezoidal doors, terraces, the
Guardhouse, llamas on the terraces, cloud forest, mist in the gorge, the PeruRail blue-and-gold train by the river.
The horn is the hero: drawn bigger and nearer than true (STYLE.md 1), summit at 61 % of the width.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import galib as g  # noqa: E402
from galib import path, smooth_path  # noqa: E402
from huayna_potosi import llama  # noqa: E402  (the slot-2 Andean llama drawer)

PEAK = "huayna-picchu"
SX, SY = 975.0, 210.0
# the horn's skyline, traced from ref-3 (tile px x 2.67, +150 in y), left base at the Huchuy saddle
HORN = [(780, 470), (812, 420), (842, 372), (868, 320), (894, 276), (918, 246), (944, 224), (962, 214), (975, 210),
        (992, 212), (1008, 220), (1020, 236), (1030, 262), (1044, 300), (1060, 344), (1080, 384), (1104, 404),
        (1150, 410), (1210, 418), (1290, 440), (1380, 466), (1480, 494), (1560, 512), (1640, 530)]
HUCHUY = [(470, 690), (540, 610), (600, 528), (640, 472), (672, 436), (700, 418), (722, 414), (748, 424),
          (778, 446), (808, 470), (840, 500), (880, 540)]


def fn(pts):
    def f(x):
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            if xa <= x <= xb:
                return ya + (yb - ya) * (x - xa) / max(1e-6, xb - xa)
        return pts[0][1] if x < pts[0][0] else pts[-1][1]
    return f


top = fn(HORN)
htop = fn(HUCHUY)

DAY = dict(
    sky=["#2a62b0", "#5a8ed0", "#a6c6e4", "#e2ecf0"],
    far=["#a9c0d4", "#8aa6c0", "#6c8aaa"],                       # the gorge's far ridges, blue
    hill=g.ramp_from("#3e6a62", spread=0.34),                     # nearer gorge ridges, blue-green
    broadleaf=g.ramp_from("#3c6a34", spread=0.36),                # cloud forest canopy
    conifer=g.ramp_from("#2e5430", spread=0.32),                  # Huchuy Picchu (darker, nearer)
    granite=g.ramp_from("#a09e98", spread=0.36, hue_shift=0.02),  # Machu Picchu granite cliffs
    stone=g.ramp_from("#b4ae9e", spread=0.34, hue_shift=0.02),    # the citadel's walls and terrace walls
    meadow=g.ramp_from("#84a840", spread=0.34),                   # terrace and plaza grass (kikuyu)
    thatch=g.ramp_from("#b09056", spread=0.34),                   # the Guardhouse's ichu thatch
    water=g.ramp_from("#8a8a78", spread=0.3),                     # the brown-grey Urubamba
    wall=g.ramp_from("#e6dccb", spread=0.3),                      # llamas (cream)
    wood=g.ramp_from("#7a5234", spread=0.36),                     # llamas (brown)
)
NIGHT = dict(
    far=["#3a4680", "#323c72", "#2a3266"],
    hill=["#262e60", "#1e2552", "#171d46", "#12163a"],
    broadleaf=["#1e2a54", "#182248", "#121a3c", "#0e1432"],
    conifer=["#18204a", "#141a40", "#101536", "#0c102c"],
    granite=["#6a70a4", "#555b90", "#40467a", "#2e3364"],
    stone=["#5a5e94", "#484c80", "#363a6c", "#282c58"],
    meadow=["#2a3462", "#222a54", "#1a2148", "#14193c"],
    thatch=["#40406c", "#34345e", "#28284e", "#1e1e40"],
    water=["#4a5690", "#3a4680", "#2c366c", "#20285a"],
    wall=["#6a6c9c", "#55588a", "#40426e", "#2e3056"],
    wood=["#2e2a50", "#242044", "#1a1838", "#12102c"],
)


def scallop_band(s, topf, x0, x1, depth, ink, seed):
    """A band hung from a skyline with a scalloped lower edge (rounded crowns 18-32 units wide, uneven depth)."""
    r = random.Random(seed)
    up = [(x, topf(x) - 2) for x in range(int(x0), int(x1) + 1, 6)]
    lo = []
    x = float(x1)
    while x > x0:
        # c5 (audit-c4 #34: an even row of small scallops, a lace trim): crowns of mixed size in ragged stands,
        # with an occasional gap where the band thins to a sliver
        gap = r.random() < 0.18
        w = r.uniform(22, 44) if gap else r.choice([r.uniform(16, 26), r.uniform(26, 40), r.uniform(40, 60)])
        d = depth * (r.uniform(0.15, 0.3) if gap else r.uniform(0.55, 1.4))
        xm = max(x0, x - w)
        for k in range(5):
            t = k / 4
            xx = x - (x - xm) * t
            lo.append((xx, topf(xx) + d * (0.55 + 0.45 * math.sin(math.pi * t))))
        x = xm
    s.p(path(up + lo), ink)


def canopy_rows(s, P, ramp, topf, x0, x1, rows, seed, lt, step=1, bump=(20, 32)):
    """Cloud-forest canopy as rows of crown masses following the slope: each mass a ragged top of rounded crowns
    (>= grain), its sun side lit, the rest in the body ink, gaps of the darker slope between (STYLE.md 10)."""
    r = random.Random(seed)
    for dy, hh in rows:
        x = x0 + r.uniform(-30, 10)
        while x < x1:
            w = r.uniform(70, 160)
            pts = []
            xx = x
            while xx < x + w:
                bw = r.uniform(*bump)
                env = math.sin(math.pi * min(1.0, max(0.0, (xx - x) / w))) ** 0.7
                pts += [(xx, topf(xx) + dy - hh * env * r.uniform(0.7, 0.95)),
                        (xx + bw * 0.5, topf(xx + bw * 0.5) + dy - hh * env * r.uniform(0.9, 1.1) - 5)]
                xx += bw
            base = [(x + w - j * w / 4, topf(x + w - j * w / 4) + dy + r.uniform(10, 22)) for j in range(5)]
            s.p(smooth_path(pts + base), P.ink(ramp, step + 1))
            n = max(3, int(len(pts) * r.uniform(0.45, 0.6)))
            lit_top = pts[:n] if lt < 0 else pts[-n:]
            lit_bot = [(px + 4, py + 15 * math.sin(math.pi * (i + 0.5) / n) + 5) for i, (px, py) in enumerate(lit_top)]
            s.p(smooth_path(lit_top + lit_bot[::-1]), P.ink(ramp, step))
            x += w + r.uniform(20, 90)


def gorge(s, P, lt):
    """The far ridges of the Urubamba gorge (silhouettes), the river ribbon deep on the left, the PeruRail train."""
    # far ridges: steep forested spurs falling into the gorge, two value steps
    # c5 (audit-c4 #35: the far range climbed into the title box): its left end lowered below the title area
    f1 = [(-20, 372), (90, 364), (200, 384), (300, 376), (420, 392), (540, 380), (640, 410), (700, 440), (700, 800),
          (-20, 800)]
    s.p(smooth_path(f1), P.ink("far", 1))
    for xa, xb, ya in []:  # (c2 draft: shaded spur wedges read as panels)
        s.p(path([(xa + 30, ya), (xb, ya + 40), (xb + 80, 800), (xa + 60, 800)]), P.ink("far", 2))
    f2 = [(1100, 380), (1240, 300), (1340, 262), (1440, 290), (1540, 268), (1620, 284), (1620, 700), (1100, 700)]
    s.p(smooth_path(f2), P.ink("far", 1))
    pass
    # the nearer gorge wall on the left, falling to the river (blue-green, its east face in shade)
    river = [(440, 700), (400, 738), (350, 772), (290, 800), (220, 824), (140, 842), (40, 854), (-20, 858)]
    w1 = [(-20, 400), (60, 412), (150, 456), (230, 530), (290, 620), (350, 680), (440, 700)] + river[1:]
    s.p(smooth_path(w1), P.ink("hill", 1))
    # c2 polish: the forest crowns along the gorge wall's crest (scalloped, lit), so the wall reads as cloud forest
    scallop_band(s, fn(w1[:7]), -20, 430, 26, P.ink("hill", 0), seed=31)
    s.p(smooth_path([(150, 456), (230, 530), (290, 620), (350, 680), (440, 700), (350, 772), (220, 824),
                     (190, 700), (170, 560)]), P.ink("hill", 2))
    # the near side of the gorge below the river: Huchuy Picchu's forested slope, darkest (near band)
    s.p(smooth_path([(-20, 858), (140, 846), (290, 806), (400, 740), (470, 690), (560, 640), (640, 620), (760, 640),
                     (760, 1040), (-20, 1040)]), P.ink("conifer", 2))
    left = [(x - 3 - (700 - y) * -0.03, y) for x, y in river]
    right = [(x + 3 + (y - 700) * 0.04, y + 3) for x, y in river]
    s.p(smooth_path(left + right[::-1]), P.ink("water", 0))
    return river


def horn(s, P, lt):
    """Huayna Picchu: the forested horn with its granite east face and cliff bands, Inca terraces under the summit."""
    sky_line = [(x, top(x)) for x in range(760, 1625, 4)]
    body = [(760, 520)] + sky_line + [(1620, 900), (760, 900)]
    s.p(path(body), P.ink("broadleaf", 1))
    cid = s.clip(path(body))
    s.add(f'<g clip-path="url(#{cid})">')
    # the shaded east half of the horn (light from the left): one broad face from the summit down, stepped edge
    s.p(path([(SX + 6, SY + 2), (1008, 220), (1030, 262), (1060, 344), (1104, 404), (1300, 440), (1620, 530),
              (1620, 760), (1000, 760), (1010, 600), (990, 480), (985, 360), (978, 260)]), P.ink("broadleaf", 2))
    # the near-vertical granite east face: pale slabs with darker water streaks, anchored at the skyline
    face = [(1012, 226), (1030, 262), (1046, 304), (1062, 346), (1082, 386), (1100, 420), (1090, 520), (1070, 600),
            (1046, 650), (1030, 560), (1020, 460), (1012, 360), (1004, 280)]
    s.p(smooth_path(face), P.ink("granite", 1))
    # c4: the parallel water-streak strips read as organ pipes (style c3 sev 3): two unequal facets split by one
    # diagonal, the lower-right in shade, and two diagonal ledges anchored at the face's left edge
    # c5 (audit-c4 #29: a pale strip with two thin pale ledges read as organ pipes and sticks): four unequal facets
    # with leaning boundaries -- a lit upper slab, the mid face, the lower-right in shade -- a notch step, and one
    # broad diagonal ledge carrying cloud-forest green
    s.p(path([(1046, 304), (1062, 346), (1082, 386), (1100, 420), (1090, 520), (1070, 600), (1046, 650), (1040, 560),
              (1050, 440)]), P.ink("granite", 2))
    s.p(path([(1012, 226), (1030, 262), (1044, 300), (1040, 352), (1026, 396), (1016, 372), (1006, 290)]),
        P.ink("granite", 0))
    s.p(path([(1050, 440), (1072, 470), (1094, 470), (1090, 520), (1064, 500)]), P.ink("granite", 1))
    s.p(path([(1022, 452), (1046, 474), (1072, 504), (1092, 524), (1090, 544), (1064, 530), (1040, 506),
              (1024, 484)]), P.ink("broadleaf", 1))
    # canopy: the sunlit crowns along the west skyline and the east ridge as scalloped bands hung from the skyline
    # (each scallop a crown >= grain), the canopy's lumpy texture without loose squiggles
    scallop_band(s, top, 790, 968, 34, P.ink("broadleaf", 0), seed=3)
    scallop_band(s, top, 1110, 1620, 22, P.ink("broadleaf", 1), seed=5)
    # c4: the two granite slabs on the west flank and the summit terrace bars read as floating stones / antennas
    # at app size: dropped (the canopy carries the flank)
    s.add("</g>")
    # Huchuy Picchu: the small dark cone in front, its east side in shade, canopy masses
    hb = [(x, htop(x)) for x in range(470, 881, 6)]
    body2 = hb + [(880, 760), (470, 760)]
    s.p(path(body2), P.ink("conifer", 1))
    hc = s.clip(path(body2))
    s.add(f'<g clip-path="url(#{hc})">')
    s.p(path([(724, 414), (748, 424), (778, 446), (808, 470), (840, 500), (880, 540), (880, 760), (760, 760),
              (740, 560), (730, 470)]), P.ink("conifer", 2))
    scallop_band(s, htop, 560, 722, 30, P.ink("conifer", 0), seed=9)
    pass  # (c2 polish: the floating granite oval on Huchuy dropped)
    s.add("</g>")


def roofless(s, P, x, y, w, h, gable, lt, seed):
    """An Inca house shell: granite walls (lit front, shaded side), a steep triangular gable on some, a
    trapezoidal doorway (dark), no roof."""
    r = random.Random(seed)
    sw = w * 0.3
    s.rect(x, y - h, w, h, P.ink("stone", 1))
    sx = x + w if lt < 0 else x - sw
    s.p(path([(sx, y - h), (sx + sw, y - h - sw * 0.25), (sx + sw, y - sw * 0.25), (sx, y)]) if lt < 0 else
        path([(sx + sw, y - h), (sx, y - h - sw * 0.25), (sx, y - sw * 0.25), (sx + sw, y)]), P.ink("stone", 2))
    if gable:
        s.p(path([(x + w * 0.15, y - h + 1), (x + w * 0.5, y - h - w * 0.55), (x + w * 0.85, y - h + 1)]),
            P.ink("stone", 0))
    if w >= 34:
        dx = x + w * r.uniform(0.3, 0.6)
        s.p(path([(dx - w * 0.1, y), (dx - w * 0.07, y - h * 0.62), (dx + w * 0.07, y - h * 0.62), (dx + w * 0.1, y)]),
            P.ink("stone", 3))


def citadel(s, P, lt):
    """The citadel on the saddle: terraces first, the green Main Plaza, the grey maze of roofless houses in tiers,
    denser in the centre, thinning to lone shells at the edges (STYLE.md 11)."""
    # the saddle ground under the citadel (grass with granite showing), drawn over the peaks' feet
    sad = [(500, 700), (600, 600), (700, 560), (820, 548), (1000, 552), (1150, 566), (1260, 600), (1340, 660),
           (1420, 860), (480, 860)]
    s.p(smooth_path(sad), P.ink("meadow", 2))
    # grass between the house tiers (the lawns and terrace treads of the citadel), irregular
    for pts in ([(600, 640), (700, 600), (760, 610), (720, 650), (640, 680)],
                [(1080, 600), (1180, 590), (1260, 620), (1200, 640)],
                [(620, 740), (760, 716), (900, 726), (1000, 750), (800, 770)]):
        s.p(smooth_path(pts), P.ink("meadow", 1))
    # terraces stepping down the left (west) side and the right (east) side: grass tops over lit stone faces,
    # curving with the slope, uneven lengths (never a ruled ladder)
    r = random.Random(17)
    for k in range(4):
        ya = 620 + k * 24
        xa, xb = 560 - k * 18 + r.uniform(-6, 6), 700 - k * 6 + r.uniform(-10, 10)
        s.p(smooth_path([(xa, ya + 10), (xa + 20, ya), (xb, ya - 6), (xb + 12, ya + 2), (xb, ya + 6), (xa + 20, ya + 12)]),
            P.ink("meadow", 0))
        s.p(smooth_path([(xa + 10, ya + 12), (xb, ya + 6), (xb + 6, ya + 12), (xa + 22, ya + 20)]), P.ink("stone", 1))
    for k in range(3):
        ya = 640 + k * 26
        xa, xb = 1120 + k * 20 + r.uniform(-6, 6), 1280 + k * 26 + r.uniform(-8, 8)
        s.p(smooth_path([(xa, ya + 2), (xa + 14, ya - 6), (xb, ya - 4), (xb + 10, ya + 6), (xa + 10, ya + 8)]),
            P.ink("meadow", 0))
        s.p(smooth_path([(xa + 10, ya + 8), (xb + 10, ya + 6), (xb + 6, ya + 14), (xa + 12, ya + 16)]), P.ink("stone", 1))
    # the Main Plaza: one bright green lawn in the middle of the maze
    s.p(smooth_path([(780, 640), (900, 628), (1000, 634), (1010, 664), (880, 676), (770, 668)]), P.ink("meadow", 0))
    # houses: upper tier along the ridge, a middle tier round the plaza, a lower tier; clusters of 2-5
    # c2: dense, irregular clusters (the citadel is a grey maze, not houses dotted on a lawn); houses overlap a
    # little so each cluster reads as one walled block with gables and doorways
    tiers = [(586, [(740, 6), (880, 7), (1020, 6), (1130, 4)], 30, 18),
             (626, [(690, 4), (1060, 6), (1170, 3)], 32, 20),
             (672, [(640, 4), (800, 5), (1000, 6)], 34, 22),
             (712, [(700, 5), (860, 6), (1100, 5)], 36, 24),
             (752, [(780, 4), (1000, 5)], 38, 26)]
    for y, clusters, w, h in tiers:
        for cx, n in clusters:
            # c2 polish: one walled block per cluster (stepped roofline of 2-n shells, 1-2 gables, 1-2 doorways,
            # one shaded end) -- separate shells with their own sides pushed the edge density to 0.041
            x0 = cx - n * w * 0.46
            yy = y + r.uniform(-4, 4)
            tops = []
            xx = x0
            for j in range(n):
                ww = w * r.uniform(0.8, 1.1)
                hh = h * r.uniform(0.85, 1.2)
                tops.append((xx, ww, hh))
                xx += ww
            x1 = xx
            outline = [(x0, yy)]
            for (tx, ww, hh) in tops:
                outline += [(tx, yy - hh), (tx + ww, yy - hh)]
            outline += [(x1, yy)]
            s.p(path(outline), P.ink("stone", 1))
            sw = w * 0.3
            s.p(path([(x1, yy - tops[-1][2]), (x1 + sw, yy - tops[-1][2] - sw * 0.25), (x1 + sw, yy - sw * 0.25),
                      (x1, yy)]), P.ink("stone", 2))
            for (tx, ww, hh) in r.sample(tops, min(len(tops), r.choice([0, 1, 1]))):
                s.p(path([(tx + ww * 0.15, yy - hh + 1), (tx + ww * 0.5, yy - hh - ww * 0.55),
                          (tx + ww * 0.85, yy - hh + 1)]), P.ink("stone", 1))
            for (tx, ww, hh) in r.sample(tops, 1):
                dx = tx + ww * 0.5
                s.p(path([(dx - ww * 0.13, yy), (dx - ww * 0.09, yy - hh * 0.62), (dx + ww * 0.09, yy - hh * 0.62),
                          (dx + ww * 0.13, yy)]), P.ink("stone", 3))
    for y, clusters, w, h in []:
        for cx, n in clusters:
            for j in range(n):
                xx = cx + (j - n / 2) * w * r.uniform(0.85, 1.0)
                yy = y + r.uniform(-4, 4)
                roofless(s, P, xx, yy, w * r.uniform(0.8, 1.15), h * r.uniform(0.85, 1.2), r.random() < 0.25, lt,
                         r.randrange(9999))
    # two re-thatched houses (the steep hipped ichu roofs of the restored buildings)
    for x, y, w in [(910, 590, 30), (1180, 700, 34)]:
        s.rect(x, y - 16, w, 16, P.ink("stone", 0))
        s.p(path([(x - 4, y - 15), (x + w * 0.3, y - 16 - w * 0.7), (x + w * 0.7, y - 16 - w * 0.7), (x + w + 4, y - 15)]),
            P.ink("thatch", 1))
        s.p(path([(x + w * 0.7, y - 16 - w * 0.7), (x + w + 4, y - 15), (x + w + 10, y - 18), (x + w * 0.76, y - 16 - w * 0.72)]),
            P.ink("thatch", 2))


def guardhouse(s, P, lt):
    """The Guardhouse (Casa del Guardian): granite walls ~2.5 m, a tall steep hipped ichu thatch deeper than the
    walls, a shaggy eave; trapezoidal doorway; on the top terrace at the right."""
    x, y, w, h = 1360, 742, 150, 64
    sw = 50
    s.rect(x, y - h, w, h, P.ink("stone", 0))
    s.p(path([(x + w, y - h), (x + w + sw, y - h - 14), (x + w + sw, y - 14), (x + w, y)]), P.ink("stone", 2))
    # roof: front hip plane (lit), the side plane (shade), tall: about 1.4x the wall height
    rh = h * 1.45
    s.p(path([(x - 12, y - h + 8), (x + w * 0.22, y - h - rh), (x + w * 0.78, y - h - rh), (x + w + 12, y - h + 8)]),
        P.ink("thatch", 1))
    s.p(path([(x + w * 0.78, y - h - rh), (x + w + 12, y - h + 8), (x + w + sw + 10, y - h - 6),
              (x + w * 0.78 + sw * 0.8, y - h - rh - 12)]), P.ink("thatch", 2))
    # the shaggy eave: a band of blunt thatch tufts (>= grain)
    tufts = [(x - 12, y - h + 8)]
    xx = x - 12
    while xx < x + w + 12:
        tufts += [(xx + 6, y - h + 16), (xx + 12, y - h + 8)]
        xx += 12
    s.p(path(tufts + [(x + w + 12, y - h + 2), (x - 12, y - h + 2)]), P.ink("thatch", 2))
    # the ridge pole tie and lit thatch strokes: two lines of light
    s.p(path([(x + w * 0.3, y - h - rh * 0.7), (x + w * 0.36, y - h - rh * 0.7), (x + w * 0.2, y - h - 2),
              (x + w * 0.13, y - h - 2)]), P.ink("thatch", 0))
    s.p(path([(x + w * 0.55, y - h - rh * 0.8), (x + w * 0.6, y - h - rh * 0.8), (x + w * 0.62, y - h - 2),
              (x + w * 0.56, y - h - 2)]), P.ink("thatch", 0))
    # trapezoidal doorway and window niche
    dx = x + w * 0.38
    s.p(path([(dx, y), (dx + 4, y - 44), (dx + 24, y - 44), (dx + 28, y)]), P.ink("stone", 3))
    s.p(path([(x + w * 0.72, y - 24), (x + w * 0.73, y - 42), (x + w * 0.83, y - 42), (x + w * 0.84, y - 24)]),
        P.ink("stone", 3))


def terraces_near(s, P, H, lt):
    """The near agricultural terraces curving down to the left from the Guardhouse: grass treads over 2-3 m dry-stone
    retaining walls (lit faces, a shaded run where the wall turns), the lowest tread the calm foot."""
    # c4: three equal parallel bands read as ruled strips (style c3 sev 2): unequal tread depths, each terrace its
    # own curvature and wall height
    # c5 (audit-c4 #32: still three straight parallel bands): four terraces of unequal depth, each a curved contour
    # (flat under the Guardhouse, bending down to the left), with its own sway and a wall that grows toward the bend
    def edge(i):
        y0 = 744 + (0, 58, 150, 236)[i]
        k = (1.0, 1.12, 1.3, 1.5)[i]
        pts = []
        for x in range(1640, -41, -60):
            t = (1640 - x) / 1680.0
            pts.append((x, y0 - 30 + 270 * k * t ** 1.7 + 7 * math.sin(x / 140.0 + i * 1.7)))
        return pts
    for i in range(4):
        e = edge(i)
        s.p(smooth_path(e, close=False) + f" L-40,{H + 20} L1640,{H + 20} Z", P.ink("meadow", 1))
        wall = [(x, y + (14, 22, 16, 26)[i] * (0.7 + 0.7 * (1640 - x) / 1680.0)) for x, y in e]
        s.p(smooth_path(e, close=False) + " " + " ".join(f"L{x:.1f},{y:.1f}" for x, y in wall[::-1]) + " Z",
            P.ink("stone", 1))
        s.p(smooth_path(wall, close=False) + f" L-40,{H + 20} L1640,{H + 20} Z", P.ink("meadow", 1 if i < 3 else 0))


def build(mode, W, H):
    P = g.palette(mode, **(NIGHT if mode == "night" else DAY))
    s = g.Svg(W, H)
    lt = -1
    g.sky(s, P, horizon=620)
    if P.night:
        g.night_sky(s, P, seed=21, n=220, ymax=520, moon_xy=(700, 140),
                    avoid=lambda x, y: math.hypot(x - 700, y - 140) < 90 or (x > 760 and y > top(x) - 8))
    else:
        g.cloud(s, P, 1360, 170, 260, 46, seed=14, name="cumulus-right", light=lt)
        g.cloud(s, P, 780, 120, 150, 28, seed=33, name="cumulus-small", light=lt, tone=0)
    river = gorge(s, P, lt)
    # c4: the mist strip with a ruled base (style c3 sev 2) dropped: the gorge stays calm
    pass
    # the PeruRail train (blue and gold) along the river, and the lights of Aguas Calientes at night
    lights = g.train(s, P, 40, 868, cars=3, carw=24, h=10, body="#1f3d7a" if not P.night else "#232a5a",
                     name="perurail")
    if P.night:
        g.far_town(s, P, 120, 260, 856, 12, seed=4, ramp="stone", roofk="stone", name="aguas-calientes")
    horn(s, P, lt)
    citadel(s, P, lt)
    terraces_near(s, P, H, lt)
    # the near forest corner falling into the gorge (bottom left, ref-1): darkest band, canopy masses lit on top
    nf = [(-20, 830), (120, 836), (260, 870), (370, 930), (430, 1000), (450, 1040), (-20, 1040)]
    s.p(smooth_path(nf), P.ink("conifer", 2))
    scallop_band(s, fn(nf[:6]), -20, 440, 30, P.ink("conifer", 0), seed=23)
    # c4: the Guardhouse at 0.66 about its foot (style c3: far bigger than the citadel's houses at that distance)
    s.add('<g transform="translate(1435,742) scale(0.66) translate(-1435,-742)">')
    guardhouse(s, P, lt)
    s.add("</g>")
    if P.night:
        # c4 (style c3 sev 2: no light anywhere): the Guardhouse doorway lit, lamps along the visitors' path
        with g.mark(s, "guardhouse-lights", "lights"):
            s.p(path([(1424, 742), (1427, 713), (1440, 713), (1443, 742)]), P["lamp"])
            for (lx, ly) in [(1290, 752), (1560, 760), (1180, 770)]:
                g.lamp(s, P, lx, ly, r=3.0)
    with g.mark(s, "terrace-llamas", "animals"):
        llama(s, P, 1150, 850, 80, "wall", facing=-1, tassel=P["flag_red"], lt=lt)
        llama(s, P, 1260, 842, 74, "wood", facing=1, tassel=P["flag_yellow"], lt=lt)
        llama(s, P, 1470, 930, 104, "wall", facing=-1, tassel=P["flag_red"], lt=lt)
    if not P.night:
        with g.mark(s, "visitors", "people"):
            g.person(s, P, 1330, 754, 30, light=lt)
            g.person(s, P, 1560, 760, 28, coat="#2a5aa8", light=lt)
        g.birds(s, P, [(420, 360), (446, 350), (470, 366)], s=8, name="condors")
    return s.text()


if __name__ == "__main__":
    if not os.environ.get("GA_OUT"):
        sys.exit("export GA_OUT=/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age first")
    hours = tuple(sys.argv[1:]) or ("noon", "night")
    g.render_set(build, PEAK, hours=hours, wall_mode="noon" if "noon" in hours else None,
                 out=os.environ["GA_OUT"], layers=True)
