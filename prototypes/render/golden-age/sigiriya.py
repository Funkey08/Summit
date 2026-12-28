"""Sigiriya (Lion Rock) from the western water gardens, Sri Lanka -- golden-age poster on galib + STYLE.md.

Run:  export GA_OUT=/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age
      nice uv run --with numpy --with pillow --with skia-python python sigiriya.py
References (references/sigiriya/): ref-4 (the west face: a broad bulging block, rounded overhanging north prow
at the left, shoulders stepping down at the right, flat treed top, grey gneiss with black water streaks and
rust-orange flaked patches, curved sheet joints, the orange-pink Mirror Wall band a third of the way up), ref-1/
ref-6 (the garden axis: red laterite path, sunken brick-lined pools, lawns, big trees), ref-2 (the low forest
skirt), ref-5 (clear dry-season morning). _culture/notes.md: the lion's paws terrace, frangipani, toque
macaques, tuk-tuks, the moat. The rock is the hero: drawn larger than the true 8.5 deg; the forest is a LOW skirt
(notes fault 1); pools are SUNK into the lawn (fault 3).
Moving elements (galib.mark): birds, glints, lights, monkeys, tuk-tuk, stars.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import galib as g  # noqa: E402
from galib import path, mix  # noqa: E402
from poster import smooth_path  # noqa: E402

PEAK = "sigiriya"
FOOT = 560        # cliff foot (hidden by the forest skirt)
HOR = 690         # garden eye-level horizon
VX = 1000         # vanishing point of the garden axis (under the rock's centre)

# the rock's outline traced from ref-4 (left = north prow, overhanging; right = stepped rounded shoulders)
ROCK = [(668, FOOT + 10), (662, 520), (650, 470), (640, 420), (642, 372), (654, 330), (676, 300), (706, 280),
        (760, 268), (860, 258), (980, 256), (1100, 262), (1196, 270), (1236, 276), (1252, 290), (1300, 296),
        (1350, 304), (1384, 322), (1398, 346), (1404, 372), (1432, 392), (1460, 420), (1474, 460), (1470, 500),
        (1456, 540), (1440, FOOT + 10)]


def rock_top(x):
    pts = [p for p in ROCK if p[1] < 400]
    best = None
    for (xa, ya), (xb, yb) in zip(ROCK, ROCK[1:]):
        if min(xa, xb) <= x <= max(xa, xb) and xa != xb:
            y = ya + (yb - ya) * (x - xa) / (xb - xa)
            best = y if best is None else min(best, y)
    return best if best is not None else 400


DAY = dict(
    rock=["#d6a87c", "#b8845e", "#8c5e46", "#5e4036"],          # c5: orange-ochre gneiss (ref-4/ref-5; lit, mid, shade, deep)
    rust=["#d89060", "#b8704a", "#8e5a42"],
    mirror=["#f0a07a", "#d8805e", "#b0644c"],                    # the Mirror Wall's orange-pink plaster
    hill=["#7aa04e", "#5a8644", "#41683c", "#2c4c32"],           # forest skirt + canopy
    broadleaf=["#86ac52", "#628e44", "#46703c", "#30523a"],
    lawn=["#a8c858", "#8ab04a", "#6c943e"],
    laterite=["#d6744a", "#b85a3a", "#8e4430"],
    brick=["#9a4a36", "#7a3a2e", "#5a2c26"],
    water=["#a4d4dc", "#6aaebe", "#3e8296", "#245a70"],
    frangi=["#fdf8ea", "#f4d478", "#dcb058"],
    tuk=["#2e8a5a", "#226a46", "#184c34"],
    monkey=["#b08a62", "#8a6a4a", "#5e4a38"],
)
NIGHT = g.night_of(DAY)
NIGHT.update(rock=["#8c90c4", "#6c70a4", "#4c5084", "#363a68"], rust=["#7a6a98", "#625488", "#4a4070"],
             mirror=["#9a7aa0", "#7e6090", "#624c78"], lawn=["#2a3262", "#222a56", "#1a204a"],
             laterite=["#4a3e6a", "#3c325c", "#2e284e"], water=["#3a4a8a", "#2a3a76", "#1e2c62", "#141e4c"],
             tuk=["#1e3a50", "#162e44", "#102236"])
# night: fewer, merged inks (STYLE.md 2: 6-20 night inks): plants share one moonlit ramp, rust/monkeys the rock's
NIGHT.update(broadleaf=NIGHT["hill"], palm=NIGHT["hill"], lawn=[NIGHT["hill"][0]] + NIGHT["hill"][:2], tuk=NIGHT["hill"][1:],  # c5: lawn lifted a step over the jungle
             rust=NIGHT["rock"][1:], monkey=NIGHT["rock"][1:], brick=NIGHT["laterite"], wood=NIGHT["hill"][2:] + NIGHT["hill"][2:])
OVER = {"noon": DAY, "night": NIGHT}


def build(mode, W, H):
    P = g.palette(mode, **OVER[mode])
    s = g.Svg(W, H)
    lt = -1 if P["light"] == "left" else 1
    night = P.night
    g.sky(s, P, horizon=HOR)
    moon = (1500, 130)
    if night:
        g.night_sky(s, P, seed=29, n=180, ymax=480, moon_xy=moon,
                    avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 80 or (630 < x < 1480 and y > 240))
        g.moon(s, P, moon[0], moon[1], r=30)
    # ---- flat forest horizon far behind (no ranges behind the rock)
    far = [(x, 650 + 5 * math.sin(x / 40.0) + 3 * math.sin(x / 13.0)) for x in range(-10, 1621, 10)]
    s.p(path(far + [(1620, HOR + 20), (-10, HOR + 20)]), mix(P.ink("far", 1), P.ink("hill", 1), 0.45))
    # ---- THE ROCK: the keeper's cliff_face (few unequal facets, diagonal boundaries) clipped to the traced
    # bulging outline, then the place's own marks: sheet-joint bands, rust flakes, a few water streaks, the
    # Mirror Wall band, the treed top
    rd = path(ROCK)
    rc = s.clip(rd)
    s.add(f'<g clip-path="url(#{rc})">')
    g.cliff_face(s, lambda x: rock_top(x) - 2, 630, 1480, FOOT + 20, P.ink("rock", 0), P.ink("rock", 1), seed=7,
                 light=lt, deep=P.ink("rock", 2), n=4, dip=0.03, beds=2)
    # the prow's and the right shoulder's turned-away sides (shade), following the bulging outline
    s.p(path([(1300, 296), (1350, 304), (1384, 322), (1398, 346), (1404, 372), (1432, 392), (1460, 420), (1474, 460),
              (1470, 500), (1456, 540), (1440, FOOT + 20), (1380, FOOT + 20), (1390, 470), (1370, 400), (1330, 340)]),
        P.ink("rock", 0) if (lt > 0 or night) else P.ink("rock", 2))  # c5: at night the moon (right) lights this flank
    # sheet joints: long, gently curving bands across the face (ref-4), uneven spacing, tapering ends
    rg = random.Random(13)
    for (y0, x0, x1, th, bow) in [(404, 700, 1010, 15, 12), (398, 1080, 1380, 13, 10), (452, 650, 900, 16, -6)]:  # c5
        up = [(x, y0 + bow * math.sin(math.pi * (x - x0) / (x1 - x0)) + 0.02 * (x - x0)) for x in range(x0, x1 + 1, 16)]
        lo = [(x, y + th * math.sin(math.pi * (x - x0) / (x1 - x0)) ** 0.5) for x, y in up][::-1]
        s.p(path(up + lo), P.ink("rock", 2))
    # rust-orange flaked patches: broad irregular shapes (ref-4 lower left and centre)
    # c5: the rust ellipses read as stickers; the fresco pocket is ONE shaded overhang cut under a bulge (ref-4)
    s.p(smooth_path([(770, 420), (840, 413), (920, 414), (968, 421), (920, 430), (840, 432)]), P.ink("rock", 2))
    # water streaks: a few broad, soft-ended dark stains hanging from the top's overhang, varied (not a comb)
    for (x, w, ln) in [(780, 44, 170), (842, 52, 120), (1060, 36, 200), (1150, 70, 96), (1236, 40, 150)]:
        y0 = rock_top(x) + 2
        s.p(path([(x - w * 0.5, y0), (x + w * 0.5, y0), (x + w * 0.42, y0 + ln * 0.55), (x + w * 0.12, y0 + ln),
                  (x - w * 0.2, y0 + ln * 0.8), (x - w * 0.46, y0 + ln * 0.4)]), mix(P.ink("rock", 1), P.ink("rock", 2), 0.6))
    # the Mirror Wall gallery band: orange-pink, a third of the way up, rising slightly to the right
    mw = [(690, 512), (1180, 496)]
    for (a_, b_) in ((700, 930), (958, 1160)):  # c5c: two stretches, broken at the spiral stair (one long plank read as a ruler)
        ya_, yb_ = 514 - (a_ - 700) * 0.04, 514 - (b_ - 700) * 0.04
        s.p(path([(a_, ya_), (b_ - 30, yb_ + 1), (b_, yb_ + 2), (b_ - 30, yb_ + 6), (a_, ya_ + 6)]), P.ink("mirror", 1))
        s.p(path([(a_, ya_ + 6), (b_ - 30, yb_ + 6), (b_, yb_ + 2), (b_ - 16, yb_ + 12), (a_ + 10, ya_ + 15)]), P.ink("rock", 3))
    # the gallery's spiral stair cage above the band (a dark slot with a lit post)
    s.rect(960, 452, 12, 46, P.ink("rock", 3))
    s.rect(963, 452, 4, 46, P.ink("mirror", 1))
    s.add("</g>")
    # the treed flat top: a fringe of small trees and scrub along the summit (ref-4)
    tg = random.Random(3)
    x = 700
    while x < 1240:
        y = rock_top(x)
        if tg.random() < 0.55:
            r = tg.uniform(6, 19)
            s.rect(x - 1.6, y - r * 0.9, 3.2, r * 0.9, P.ink("rock", 3))
            s.p(g.blob(x, y - r * 1.2, r, r * 0.6, tg, n=7, jitter=0.2), P.ink("hill", 1))
        else:
            s.p(smooth_path([(x - 12, y + 1), (x - 6, y - 7), (x + 6, y - 8), (x + 12, y + 1)]), P.ink("hill", 2))
        x += tg.uniform(28, 96)  # c5: irregular fringe spacing
    # ---- the lion's paws terrace at the north (left) foot: a brick terrace, two great paws (rounded toes, pale
    # claws) facing out, the stair rising between them into the rock
    pw = P.ink("brick", 0) if not night else P.ink("rock", 1)
    pws = P.ink("brick", 1) if not night else P.ink("rock", 2)
    s.add('<g transform="translate(18,-10)">')  # seated on the rock's foot, toes clear of the forest skirt
    s.p(path([(640, 566), (790, 562), (796, 552), (636, 556)]), pws)            # terrace edge
    s.p(path([(700, 556), (730, 556), (722, 504), (708, 504)]), P.ink("rock", 3))  # the stair into the rock
    for c in range(5):
        s.p(path([(701 + c * 0.8, 548 - c * 10), (729 - c * 0.8, 548 - c * 10), (729 - c * 0.8, 545 - c * 10), (701 + c * 0.8, 545 - c * 10)]),
            P.ink("rock", 1))
    for (px, f) in [(668, -1), (762, 1)]:
        # the paw: a rounded mass rising to the leg, toes to the front (toward the viewer)
        s.p(smooth_path([(px - 30, 557), (px - 31, 530), (px - 26, 516), (px - 10, 510), (px + 12, 510), (px + 26, 515), (px + 31, 528),
                         (px + 30, 557)]), pw)  # c5c: a rounded brick paw (a hard box read as a crate)
        s.p(smooth_path([(px + 12 * -lt, 511), (px + 26 * -lt, 515), (px + 31 * -lt, 528), (px + 30 * -lt, 557), (px + 14 * -lt, 557)]), pws)
        s.p(path([(px - 30, 524), (px + 30, 520), (px + 30, 523), (px - 30, 527)]), pws)  # one brick course line
        for c in range(3):  # toes with pale claws
            tx = px - 18 + c * 18
            s.p(smooth_path([(tx - 9, 557), (tx - 8, 546), (tx, 541), (tx + 8, 546), (tx + 9, 557)]), pw)
            s.p(path([(tx - 3, 557), (tx, 549), (tx + 3, 557)]), P.ink("rock", 0))
    s.add("</g>")
    # ---- the forest skirt: a LOW billowy band of canopy at the cliff foot, barely wider than the rock
    sk = random.Random(17)
    pts = [(470, HOR + 6)]
    x = 520
    while x < 1600:
        y = 540 + 34 * (abs(x - 1060) / 520) ** 2 + sk.uniform(-6, 6) + max(0, 600 - x) * 1.1
        pts.append((x, y))
        x += sk.uniform(22, 40)
    pts += [(1630, 640), (1630, HOR + 20), (470, HOR + 20)]
    s.p(smooth_path(pts), P.ink("hill", 1))
    for k in range(11):  # c5: crowns of varied sizes; lit tops on some, shaded gullies between stands
        cx = sk.uniform(580, 1560)
        cy = 560 + 30 * (abs(cx - 1060) / 520) ** 2 + sk.uniform(0, 40)
        r = sk.uniform(18, 62)
        s.p(g.blob(cx, cy, r, r * sk.uniform(0.4, 0.7), sk, n=10, jitter=0.26), P.ink("hill", 2))
        if k % 3:
            s.p(g.blob(cx + r * 0.2 * lt, cy - r * 0.25, r * sk.uniform(0.45, 0.8), r * 0.3, sk, n=8, jitter=0.25), P.ink("hill", 0))
    # ---- the garden: lawns either side of the red laterite axis, converging on the rock
    s.p(path([(-10, HOR), (1620, HOR), (1620, H + 10), (-10, H + 10)]), P.ink("lawn", 1))
    # mown lawn bands converging on the axis (broad perspective wedges, alternate tone): the lawn reads as a lawn
    for k, (u0, u1) in enumerate([]):  # c5: radiating lawn bands read as rays
        def lx(u, y):
            return VX + u * 1400 * (0.02 + (y - HOR) / (H - HOR))
        s.p(path([(lx(u0, HOR + 4), HOR + 4), (lx(u1, HOR + 4), HOR + 4), (lx(u1, H + 10), H + 10), (lx(u0, H + 10), H + 10)]),
            P.ink("lawn", 0))
    s.p(path([(VX - 6, HOR), (VX + 6, HOR), (VX + 200, H + 10), (VX - 230, H + 10)]), P.ink("laterite", 0))
    s.p(path([(VX + 3, HOR), (VX + 6, HOR), (VX + 200, H + 10), (VX + 150, H + 10)]), P.ink("laterite", 1))
    # sunken pools: flat water in perspective with low brick kerbs (thin rims, steps down at the ends)
    def pool(y0, y1, side):
        def xa(y, off):
            t = (y - HOR) / (H - HOR)
            return VX + side * (40 + off) * (0.06 + t * 1.4)
        a0, a1 = xa(y0, 60), xa(y0, 470)
        b0, b1 = xa(y1, 60), xa(y1, 470)
        rim = path([(a0, y0), (a1, y0), (b1, y1), (b0, y1)])
        s.p(rim, P.ink("brick", 1))
        inset = 0.08
        wy0, wy1 = y0 + (y1 - y0) * 0.12, y1 - (y1 - y0) * 0.16
        c0, c1 = xa(wy0, 80), xa(wy0, 450)
        d0, d1 = xa(wy1, 80), xa(wy1, 450)
        s.p(path([(c0, wy0), (c1, wy0), (d1, wy1), (d0, wy1)]), s.vgrad([(0, P.ink("water", 0)), (1, P.ink("water", 2))], wy0, wy1))
        s.p(path([(c0, wy0), (c1, wy0), (c1, wy0 + 3), (c0, wy0 + 3)]), P.ink("brick", 2))  # far kerb's shadow
        return (c0 + c1 + d0 + d1) / 4, (wy0 + wy1) / 2
    pools = [pool(712, 742, -1), pool(712, 742, 1), pool(770, 840, -1), pool(770, 840, 1)]
    # pavilion islands: low brick platforms between the pools
    for side in (-1, 1):
        x0 = VX + side * 150
        s.p(path([(x0 - 40, 760), (x0 + 40, 760), (x0 + 46, 766), (x0 - 46, 766)]), P.ink("brick", 0))
    # garden trees by species: rain trees (wide umbrella crowns, high trunks) framing, mango domes, palms
    def rain_tree(x, y, h, w, seed):
        # Samanea saman: a SHORT thick trunk forking low, a huge spreading dome crown drooping at its rim
        r = random.Random(seed)
        s.p(g.blob(x, y + 4, w * 0.4, 12, r, n=8, jitter=0.1), P.ink("lawn", 2))  # its shadow on the lawn
        s.p(path([(x - 16, y), (x - 11, y - h * 0.4), (x - w * 0.3, y - h * 0.62), (x - w * 0.24, y - h * 0.66), (x, y - h * 0.48),
                  (x + w * 0.26, y - h * 0.66), (x + w * 0.31, y - h * 0.62), (x + 11, y - h * 0.4), (x + 16, y)]), P.ink("wood", 2))
        s.p(g.blob(x, y - h * 0.74, w * 0.56, h * 0.24, r, n=12, jitter=0.14), P.ink("broadleaf", 2))
        for j in range(5):  # lit crown lobes on the sun side, uneven
            lx_ = x + (j - 2) * w * 0.17 + lt * w * 0.08
            s.p(g.blob(lx_, y - h * (0.86 + 0.04 * (j % 2)), w * r.uniform(0.12, 0.18), h * 0.09, r, n=8, jitter=0.18),
                P.ink("broadleaf", 1))
    rain_tree(150, 900, 330, 380, 4)
    rain_tree(1470, 880, 310, 340, 5)
    for k, (mx, my, mr) in enumerate([(420, 712, 34), (520, 706, 26), (1560, 706, 30), (1320, 716, 36)]):
        r = random.Random(40 + k)
        s.rect(mx - 3, my - mr * 0.4, 6, mr * 0.5, P.ink("wood", 2))
        s.p(g.blob(mx, my - mr * 0.9, mr, mr * 0.75, r, n=9, jitter=0.16), P.ink("broadleaf", 3))
        s.p(g.blob(mx + lt * mr * 0.2, my - mr * 1.1, mr * 0.6, mr * 0.45, r, n=8, jitter=0.18), P.ink("broadleaf", 2))
    g.palm(s, 330, 712, 150, P.ink("palm", 1), P.ink("palm", 3), P.ink("wood", 2), light=lt, seed=2, lean=0.08)
    g.palm(s, 1240, 712, 130, P.ink("palm", 1), P.ink("palm", 3), P.ink("wood", 2), light=lt, seed=7, lean=-0.1)
    # frangipani near the entrance (white/yellow flowers, accent scale)
    fx, fy = 300, 930
    s.p(path([(fx - 5, fy), (fx - 4, fy - 46), (fx - 28, fy - 84), (fx - 22, fy - 88), (fx, fy - 58), (fx + 20, fy - 92),
              (fx + 26, fy - 88), (fx + 6, fy - 48), (fx + 6, fy)]), P.ink("wood", 1))
    for (cx, cy, r) in [(fx - 28, fy - 96, 28), (fx + 22, fy - 102, 30), (fx, fy - 116, 24)]:
        s.p(smooth_path([(cx - r, cy + 6), (cx - r * 0.6, cy - r * 0.5), (cx, cy - r * 0.6), (cx + r * 0.7, cy - r * 0.45),
                         (cx + r, cy + 6), (cx, cy + r * 0.3)]), P.ink("palm", 2))
    fr = random.Random(8)
    for k in range(8):  # blossom clusters (a few big ones read better than many specks)
        cx, cy = fx + fr.uniform(-50, 50), fy - 98 + fr.uniform(-26, 14)
        s.circle(cx, cy, 5.2, P.ink("frangi", 0))
        s.circle(cx + 1, cy + 1, 2.4, P.ink("frangi", 1))
    # ---- the moat across the foot: still water, a laterite causeway carrying the path, a brick bank
    my0 = 930
    s.p(path([(-10, my0), (1620, my0), (1620, H + 10), (-10, H + 10)]), s.vgrad([(0, P.ink("water", 1)), (1, P.ink("water", 3))], my0, H))
    bank = [(-10, my0 - 8)]
    for (xa, dy) in [(180, -4), (420, 0), (640, -6), (1360, -2), (1500, -7), (1620, -3)]:  # c5: stepped brick bank
        bank += [(xa, bank[-1][1]), (xa, my0 - 8 + dy)]
    s.p(path(bank + [(1620, my0 + 2), (-10, my0 + 2)]), P.ink("brick", 1))
    cw0 = VX - 360 + (my0 - HOR) / (H - HOR) * 0
    s.p(path([(VX - 196, my0 - 8), (VX + 170, my0 - 8), (VX + 200, H + 10), (VX - 230, H + 10)]), P.ink("laterite", 1))
    s.p(path([(VX - 196, my0 - 8), (VX + 170, my0 - 8), (VX + 172, my0 - 2), (VX - 198, my0 - 2)]), P.ink("laterite", 0))
    if not night:
        g.glints(s, P, 420, my0 + 10, H - 10, 300, 500, seed=5, name="moat-glints", n=18)
    else:
        g.moon_glitter(s, P, 1380, my0, H - 6, seed=5, n=14, spread=80)
        with g.mark(s, "garden-lamps", "lights"):  # c5: lamps at the causeway gate and the pavilion islands
            for (lx_, ly_) in [(VX - 200, my0 - 12), (VX + 174, my0 - 12), (VX - 150, 756), (VX + 150, 756)]:
                g.lamp(s, P, lx_, ly_, glow=False)
    # ---- life: visitors on the axis, toque macaques on a pool kerb, a tuk-tuk at the moat road, birds
    for (px, py, ph, coat) in [(980, 790, 30, P["flag_red"]), (1030, 820, 34, P.ink("frangi", 1)), (940, 868, 40, P["flag_blue"]),
                               (560, 820, 38, P.ink("frangi", 0)), (586, 824, 36, P["flag_red"]), (1380, 800, 34, P.ink("mirror", 0))]:
        g.person(s, P, px, py, ph, coat=coat if not night else P.ink("rock", 3), pack=False, light=lt)
    with g.mark(s, "macaques", "animals"):
        for k, (mx, my, ms) in enumerate([(830, 771, 20), (866, 773, 15), (900, 770, 18)]):  # on the pool's far kerb
            col = P.ink("monkey", 1)
            s.p(smooth_path([(mx - ms * 0.5, my), (mx - ms * 0.55, my - ms * 0.6), (mx - ms * 0.1, my - ms * 0.95),
                             (mx + ms * 0.4, my - ms * 0.7), (mx + ms * 0.5, my)]), col)
            s.circle(mx + ms * 0.15 * (1 if k % 2 else -1), my - ms * 1.1, ms * 0.28, P.ink("monkey", 0))
            s.p(f"M{mx - ms * 0.45:.1f},{my - 1:.1f} Q{mx - ms * 1.2:.1f},{my + ms * 0.2:.1f} {mx - ms * 1.1:.1f},{my + ms * 0.8:.1f} "
                f"L{mx - ms * 0.95:.1f},{my + ms * 0.8:.1f} Q{mx - ms * 1.0:.1f},{my + ms * 0.3:.1f} {mx - ms * 0.4:.1f},{my + 1.5:.1f} Z", col)
    with g.mark(s, "tuk-tuk", "trains"):
        tx, ty = 470, 922
        body = P.ink("tuk", 0)
        s.p(path([(tx, ty), (tx, ty - 34), (tx + 10, ty - 46), (tx + 58, ty - 46), (tx + 66, ty - 30), (tx + 70, ty)]), body)
        s.p(path([(tx + 10, ty - 46), (tx + 58, ty - 46), (tx + 60, ty - 40), (tx + 8, ty - 40)]), P.ink("tuk", 2))  # canvas roof
        s.p(path([(tx + 6, ty - 34), (tx + 26, ty - 34), (tx + 26, ty - 14), (tx + 4, ty - 14)]), P["win"] if not night else P.ink("tuk", 2))
        s.rect(tx + 2, ty - 10, 66, 5, P.ink("frangi", 1) if not night else P.ink("tuk", 1))
        for wx in (tx + 10, tx + 58):
            s.circle(wx, ty, 6, P.ink("rock", 3))
        if night:
            g.lamp(s, P, tx + 2, ty - 18, r=3.2)
    if not night:
        g.birds(s, P, [(1250, 200), (1276, 190), (1300, 206)])
    # ---- night: path lamps along the axis (crisp, stepped glows), the ticket hut window
    if night:
        with g.mark(s, "path-lamps", "lights"):
            for (lx, ly) in [(VX - 150, 860), (VX + 130, 860), (VX - 60, 760), (VX + 60, 760), (VX - 24, 720), (VX + 24, 720)]:
                s.rect(lx - 1.5, ly - 30 * (ly - HOR) / 200, 3, 30 * (ly - HOR) / 200, P.ink("rock", 3))
                g.lamp(s, P, lx, ly - 30 * (ly - HOR) / 200, r=2.6)
    return s.text()


if __name__ == "__main__":
    if not os.environ.get("GA_OUT"):
        sys.exit("export GA_OUT=/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age first")
    g.render_set(build, PEAK, hours=("noon", "night"), wall_mode="noon", out=os.environ["GA_OUT"], layers=True)
