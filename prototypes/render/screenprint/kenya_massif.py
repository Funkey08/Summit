"""Batian and Nelion hand-traced from references/mount-kenya/ref-1 and ref-3, as screen-print plates.

Coordinates are app-crop pixels (1280x820, summit at x 704) mapped to frame units, so the block keeps its
traced shape at every output size. The block is one massif with a crenellated top: Nelion (left) and Batian
(right, highest) split by the Gate of the Mists, a sheer left wall, Point John's lower buttress in front, a
jagged ridge falling right, vertical organ-pipe columns, thin ice in the gullies and one ice wedge in the V.
"""
import random


def massif(pr, tod, sx, knock):
    night = tod == "night"
    dusk = tod == "dusk"

    W0, S0 = 1280.0, 820.0 / 900.0
    off0 = min(max(sx * S0 - 0.55 * W0, 0), 1600 * S0 - W0)

    def A(ax, ay):  # app-crop px (1280x820) -> frame units, using the app crop's own offset
        return ((ax + off0) / S0, ay / S0)

    def AP(pts):
        return [A(x, y) for x, y in pts]

    def fill(pts, inks):
        knock(pts)
        for k, v in inks.items():
            pr.poly(k, pts, v)

    if night:
        rock, lit, dark = {"B": 1.0, "R": 0.75}, {"B": 0.75, "R": 0.7}, {"B": 1.0, "R": 0.75, "K": 0.4}
        ice = {"R": 0.45, "B": 0.2}
    elif dusk:
        rock, lit, dark = {"R": 0.6, "Y": 0.75, "B": 0.3}, {"R": 0.5, "Y": 0.85}, {"R": 0.6, "Y": 0.75, "B": 0.3, "K": 0.25}
        ice = {"R": 0.35, "Y": 0.3}
    else:
        rock, lit, dark = {"Y": 0.5, "R": 0.36, "B": 0.55}, {"Y": 0.72, "R": 0.5, "B": 0.22}, {"Y": 0.5, "R": 0.36, "B": 0.55, "K": 0.24}
        ice = {}

    left = [(400, 520), (436, 430), (462, 372), (488, 318), (512, 268), (532, 236), (548, 222), (560, 214)]
    crest = [(572, 202), (584, 194), (594, 180), (604, 186), (614, 198), (628, 212), (640, 228), (652, 210),
             (664, 192), (678, 176), (690, 164), (704, 168), (716, 178), (728, 190), (740, 198), (752, 214),
             (764, 236), (782, 246), (798, 238), (812, 252), (830, 262), (846, 254), (862, 276), (884, 290),
             (906, 286), (928, 306), (946, 300), (968, 326), (988, 322), (1012, 352), (1034, 348), (1066, 384),
             (1088, 380), (1120, 418), (1150, 434), (1180, 470)]
    outline = left + crest + [(1180, 560), (400, 560)]
    fill(AP(outline), rock)

    def top_y(ax):
        pts = left + crest
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            if x0 <= ax <= x1:
                return y0 + (y1 - y0) * (ax - x0) / (x1 - x0)
        return 560

    # lit column faces: tall straight-edged slabs from the crest, each a different width and depth
    rng = random.Random(21)
    for (x, w, ln) in [(520, 22, 170), (566, 18, 120), (604, 26, 200), (664, 16, 150), (700, 30, 230),
                       (742, 14, 110), (790, 22, 150), (850, 18, 120), (900, 24, 110), (980, 26, 90)]:
        t0, t1 = top_y(x) + 2, top_y(x + w) + 2
        slab = [(x, t0), (x + w, t1), (x + w - 3, t1 + ln * rng.uniform(0.85, 1.0)), (x + 2, t0 + ln)]
        fill(AP(slab), lit)
    # dark gullies: narrow, widening downward from the notches (the Gate of the Mists the deepest)
    for (x, w0, w1, ln) in [(640, 2, 12, 210), (548, 2, 9, 150), (728, 2, 8, 130), (812, 2, 9, 120), (884, 2, 8, 90)]:
        t = top_y(x) + 1
        g = [(x - w0, t), (x + w0, t), (x + w1 * 0.6, t + ln), (x - w1, t + ln * 0.95)]
        pr.poly("K", AP(g), 0.42 if not night else 0.5)
    # ice: thin white streaks inside the gullies (part of the face), one wedge in the V below the Gate
    for (x, ln, w) in [(640, 120, 4), (812, 70, 3), (548, 60, 3)]:
        t = top_y(x) + 26
        s = [(x - 1, t), (x + 1, t), (x + w, t + ln), (x - w * 0.6, t + ln - 4)]
        fill(AP(s), ice)
    fill(AP([(612, 398), (628, 352), (648, 404), (650, 440), (606, 442)]), ice)

    # Point John: a lower buttress in front-left, its sunlit right face orange
    pj = [(360, 560), (392, 470), (420, 420), (446, 392), (470, 384), (494, 404), (514, 440), (540, 560)]
    fill(AP(pj), dark)
    fill(AP([(470, 384), (494, 404), (514, 440), (524, 520), (480, 470)]), lit)
    # scree apron: one pale slope with tongues up the gullies, under everything nearer
    apron = [(380, 560), (470, 520), (560, 470), (612, 438), (632, 420), (650, 440), (720, 470), (812, 440),
             (830, 452), (900, 480), (1000, 470), (1180, 500), (1180, 600), (380, 600)]
    fill(AP(apron), {"B": 0.8, "R": 0.5} if night else {"Y": 0.3, "R": 0.12, "B": 0.22})
