"""Mount Sinai (Jebel Musa), Egypt, from Jebel ed-Deir, as a golden-age travel poster (night 2026-12-28, slot 3).

Run: export GA_OUT=/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age
     nice uv run --with numpy --with pillow --with skia-python python mount_sinai.py
References: references/mount-sinai/notes.md (a lumpy massif of red-pink granite domes and buttresses with deep
gullies, the summit knob with the Chapel of the Holy Trinity and a small mosque slightly higher than its
neighbours; St Catherine's Monastery as a tan granite fortress with the basilica's grey lead roof, the white bell
tower and a very dark cypress garden in the pale sandy Wadi ed-Deir; the Steps of Repentance up the gully from the
monastery; bare pink granite slabs, broom and grey-green shrubs in the foreground; no snow in March; clear deep
sky, violet haze on the far ranges), ref-4 (the granite towers and domes in morning light), ref-1/ref-3 (the
monastery and garden), _culture/notes.md (camels and Bedouin in white and black, the Egyptian flag).
The climb is a night climb to sunrise: the dawn hour (h06.00) is the poster's own moment (pilgrims on the summit,
the granite turning red), and the night shows the line of headlamps on the Camel Path and the Steps.
Built on galib (palette ramps, cliff_face, scree_apron, vary) per STYLE.md; moving parts marked: clouds, birds,
flags, lights, stars, people, animals.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import galib as g  # noqa: E402
from poster import smooth_path, blob  # noqa: E402

PEAK = "mount-sinai"
SX, SY = 990.0, 196.0
# the massif's skyline (ref-4 + notes): rounded granite domes and towers of nearly the same height, the summit knob
# a little higher and set back, the northern buttress (Ras Safsafa) lower at the left
PROFILE = [(-10, 690), (120, 650), (220, 600), (280, 540), (330, 500), (380, 430), (430, 400), (470, 360), (520, 352), (560, 318), (610, 300),
           (650, 318), (690, 290), (740, 262), (790, 270), (830, 246), (880, 236), (930, 226), (962, 206),
           (990, 196), (1020, 202), (1050, 224), (1090, 232), (1130, 256), (1180, 250), (1230, 276), (1290, 300),
           (1350, 340), (1420, 396), (1500, 452), (1600, 520), (1660, 560)]

# c5: ochre-tan/rose granite with a violet-brown shade (audit-c4: the brick red read as flat and saturated)
_DAY = dict(rock=["#e2b898", "#c9967c", "#a0726c", "#74525c"], earth=g.ramp_from("#d8a888", spread=0.45))
OVER = {
    "noon": _DAY,
    "night": {},
    "dawn": dict(rock=[g.mix(c_, "#e04a30", 0.3) for c_ in _DAY["rock"]],
                 earth=[g.mix(c_, "#d06a50", 0.25) for c_ in _DAY["earth"]]),
    "dusk": dict(rock=[g.mix(c_, "#d05040", 0.25) for c_ in _DAY["rock"]]),
}


def top(x):
    for (xa, ya), (xb, yb) in zip(PROFILE, PROFILE[1:]):
        if xa <= x <= xb:
            t = (x - xa) / (xb - xa)
            return ya + (yb - ya) * (0.5 - 0.5 * math.cos(math.pi * t))
    return PROFILE[0][1] if x < PROFILE[0][0] else PROFILE[-1][1]


def build(mode, W, H):
    P = g.palette(mode, **OVER[mode])
    s = g.Svg(W, H)
    lt = -1 if P["light"] == "left" else 1
    night, dawn = P.night, mode == "dawn"
    g.sky(s, P, horizon=640)
    moon = (480, 170)
    if night:
        g.night_sky(s, P, seed=13, n=210, ymax=520, moon_xy=moon,
                    avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 90 or y > top(x) - 10
                    or (x < 640 and y < 330 and int(x * 7 + y) % 3 != 0))
    elif dawn:
        # the sun about to rise behind the far ranges at the left-centre (the pilgrims face east)
        g.glow(s, 150, 452, 300, P["sun"], 0.35)
        g.sun_disc(s, P, 150, 452, r=30)
    else:
        g.cloud(s, P, 1420, 120, 170, 34, seed=6, name="cloud-east", light=lt)

    # ---- far ranges of the high Sinai: serrated pale violet-pink silhouettes, low contrast
    fg = random.Random(3)
    for k, (y0, ink) in enumerate([(470, P.ink("far", 0)), (520, P.ink("far", 1))]):
        pts, x = [], -10.0
        while x < 1640:
            pts.append((x, y0 + fg.uniform(-26, 18) - 40 * math.exp(-((x - 1400 + 900 * k) / 160.0) ** 2)))
            x += fg.uniform(40, 90)
        s.p(g.path(pts + [(1640, 820), (-10, 820)]), ink)

    # ---- the Jebel Musa massif: one granite body cut into a few unequal facets and towers, gullies of pale grit
    sky_line = [(x, top(x)) for x in range(-10, 1670, 4)]
    body = sky_line + [(1670, 760), (-10, 760)]
    s.p(g.path(body), P.ink("rock", 1 if night else 2))  # night: moonlit granite one step lighter
    bc = s.clip(g.path(body))
    s.add(f'<g clip-path="url(#{bc})">')
    # c3: a cluster of rounded granite domes split by gullies (notes: "not a pyramid"): each dome gets a lit plane
    # on its sun side that rounds over its crown and ends in a curved foot, each saddle a shaded gully widening down
    lit_ink = P.ink("rock", 0 if night else 1)
    sh_ink = g.mix(P.ink("rock", 2), P.ink("rock", 3), 0.5)
    peaks = [i for i in range(1, len(PROFILE) - 1) if PROFILE[i][1] < PROFILE[i - 1][1] and PROFILE[i][1] <= PROFILE[i + 1][1]]
    sads = [i for i in range(1, len(PROFILE) - 1) if PROFILE[i][1] > PROFILE[i - 1][1] and PROFILE[i][1] >= PROFILE[i + 1][1]]
    dg = random.Random(8)
    for i in peaks:
        px_, py_ = PROFILE[i]
        w = dg.uniform(150, 240)
        depth = dg.uniform(220, 360)
        a, b = (px_ - w * 0.75, px_ + w * 0.1) if lt < 0 else (px_ - w * 0.1, px_ + w * 0.75)
        crest = [(a + (b - a) * t / 10, top(a + (b - a) * t / 10) - 3) for t in range(11)]
        # a buttress face: rounded crown on the skyline, widening down to a broad blunt foot (never a drip)
        foot = [(b + 18 * -lt, py_ + depth * 0.6), (b + 30 * -lt, py_ + depth), (a - 40 * -lt, py_ + depth + 20),
                (a, top(a) + 30)]
        s.p(smooth_path(crest + foot), lit_ink)
    for i in sads:
        qx_, qy_ = PROFILE[i]
        w = dg.uniform(70, 110)
        ln = 770 - qy_
        lean = 0.28 * ln * -lt   # c5: gullies lean down-slope (vertical dark strips read as organ pipes)
        s.p(smooth_path([(qx_ - 3, qy_ + 2), (qx_ + 5, qy_ + 4), (qx_ + w * 0.5 + lean * 0.6, qy_ + ln * 0.6),
                         (qx_ + w * 0.5 + lean, qy_ + ln), (qx_ - w * 0.6 + lean, qy_ + ln * 0.95),
                         (qx_ - w * 0.3 + lean * 0.5, qy_ + ln * 0.5)]), sh_ink)
    # the shaded side of the whole massif beyond the summit (away from the light): one broad plane
    if lt < 0:
        s.p(smooth_path([(SX + 30, top(SX + 30) + 10), (SX + 120, 400), (SX + 200, 560), (SX + 260, 760), (1700, 760),
                         (1700, 300)], close=True), g.mix(P.ink("rock", 2), P.ink("rock", 3), 0.3))
    else:
        s.p(smooth_path([(SX - 30, top(SX - 30) + 10), (SX - 120, 400), (SX - 200, 560), (SX - 260, 760), (-20, 760),
                         (-20, 300)], close=True), g.mix(P.ink("rock", 2), P.ink("rock", 3), 0.3))
    # the main gully (the Steps of Repentance climb it): pale grit, narrow at the top, a blunt fan at the foot
    gx = [(1066, 330), (1110, 420), (1100, 520), (1150, 640), (1220, 760), (1060, 760), (1040, 640),
          (1050, 520), (1030, 420), (1040, 330)]
    s.p(smooth_path(gx), g.mix(P.ink("rock", 2), P.ink("earth", 2), 0.5))
    # a dark dyke cutting the granite in one straight band (ref: basalt dykes), anchored at the skyline
    pass  # (c3: the dyke read as a slash) s.p(g.path([(700, top(700) - 4), (716, top(716) - 4), (640, 640), (618, 640)]), P.ink("rock", 3))
    s.add("</g>")
    # the summit chapel (Holy Trinity, granite, gabled) and the small mosque beside it on the summit knob
    cx, cy = SX, top(SX) + 3
    st, st_sh = P.ink("stone", 0), P.ink("stone", 2)
    s.rect(cx - 16, cy - 14, 26, 14, st)
    s.p(g.path([(cx - 18, cy - 14), (cx + 12, cy - 14), (cx - 3, cy - 24)]), st_sh)
    s.rect(cx + 14, cy - 10, 12, 10, st)
    s.p(g.path([(cx + 13, cy - 10), (cx + 27, cy - 10), (cx + 20, cy - 17)]), st)

    # ---- the paths: the Camel Path zigzagging up the east (left) flank, the Steps up the gully
    cam = [(380, 760), (470, 700), (420, 640), (540, 600), (500, 540), (640, 500), (610, 440), (760, 410),
           (860, 330), (940, 260), (978, 214)]
    steps = [(1160, 760), (1110, 640), (1076, 540), (1080, 430), (1060, 330), (1000, 230)]
    for pth, wd in [(cam, 4.4), (steps, 3.4)]:
        s.add(f'<path d="{smooth_path(pth, close=False)}" stroke="{P["trail"] if not night else P.ink("earth", 2)}" '
              f'stroke-width="{wd}" stroke-linecap="round" stroke-linejoin="round" fill="none"/>')
    # a stone tea hut on the Camel Path, cut into the slope (c5: lit front, shade side, roof slab, contact shadow)
    s.p(g.path([(594, 446), (640, 446), (634, 451), (598, 451)]), P.ink("rock", 3))
    s.rect(602, 426, 30, 20, P.ink("stone", 1))
    s.rect(622 if lt < 0 else 602, 426, 10, 20, P.ink("stone", 2))
    s.p(g.path([(598, 426), (636, 426), (633, 419), (601, 419)]), P.ink("wood", 2))
    s.rect(608, 433, 6, 8, P["win"])
    if night:
        # the night climb: pilgrims' headlamps strung along the Camel Path and the Steps to the summit
        pts = []
        for pth in (cam[3:], steps[1:]):
            for (a, b) in zip(pth, pth[1:]):
                for t in (0.25, 0.7):
                    pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        g.headlamps(s, P, pts)
    if dawn:
        # pilgrims waiting for the sunrise on the summit, small dark figures against the lit sky
        with g.mark(s, "summit-pilgrims", "people"):
            for k, px in enumerate([946, 958, 1030, 1044, 1058]):
                py = top(px) + 2
                s.rect(px - 2.4, py - 12, 4.8, 12, P["bird"])
                s.circle(px, py - 14, 2.6, P["bird"])

    # ---- the talus slope and the Wadi ed-Deir: pale sandy floor, St Catherine's Monastery at the right
    talus = [(x, 700 + 30 * math.sin(x / 140.0)) for x in range(-10, 1660, 20)]
    s.p(g.path(talus + [(1660, 1030), (-10, 1030)]), P.ink("earth", 1))
    wadi = [(x, 778 + 10 * math.sin(x / 90.0 + 1)) for x in range(-10, 1660, 20)]
    s.p(g.path(wadi + [(1660, 1030), (-10, 1030)]), P.ink("sand", 1))
    # c5: the wadi track to the monastery gate (audit-c4: the sand bands were empty), with a few tamarisk tufts
    s.add(f'<path d="{smooth_path([(-10, 846), (300, 830), (620, 842), (900, 826), (1180, 818), (1330, 812)], close=False)}" '
          f'stroke="{P.ink("earth", 2)}" stroke-width="7" fill="none" stroke-linecap="round"/>')
    for (tx_, ty_, r_) in [(240, 800, 16), (560, 812, 12), (700, 798, 18), (1010, 806, 14)]:
        s.p(g.path([(tx_ - r_, ty_ + 3), (tx_ + r_, ty_ + 2), (tx_ + r_ * 0.7, ty_ + 6), (tx_ - r_ * 0.8, ty_ + 6)]),
            P.ink("earth", 2))
        s.p(smooth_path([(tx_ - r_, ty_ + 2), (tx_ - r_ * 0.5, ty_ - r_ * 0.7), (tx_ + r_ * 0.2, ty_ - r_),
                         (tx_ + r_, ty_ + 1)]), P.ink("conifer", 1) if not night else P.ink("hill", 1))
    # the monastery garden: a dense block of dark pencil cypresses and olives beside the walls
    # (c4: the whole monastery drawn 1.45x about its gate so it reads as the fortress it is, not a low box)
    mx, my = 1240, 812
    MTF = f"translate({mx + 95},{my}) scale(1.45) translate({-(mx + 95)},{-my})"
    s.add(f'<g transform="{MTF}">')
    cg_ = random.Random(55)   # c5: cypresses of unequal height and spacing in two groups (audit-c4: a comb)
    for k, (tx, hk) in enumerate([(mx - 128, 0.8), (mx - 112, 1.15), (mx - 101, 0.95), (mx - 62, 1.25),
                                  (mx - 48, 0.85), (mx - 18, 1.05)]):
        h = 70 * hk
        w_ = 6 * cg_.uniform(0.85, 1.2)
        s.p(smooth_path([(tx - w_, my), (tx - w_ + 1, my - h * 0.6), (tx, my - h), (tx + w_ - 1, my - h * 0.6),
                         (tx + w_, my)]), P.ink("conifer", 2))
    # olives in front of the cypresses: three grey-green round crowns on short trunks (no lens)
    for (ox, oh, sd) in [(mx - 116, 30, 41), (mx - 70, 36, 42), (mx - 26, 28, 43)]:
        s.rect(ox - 2.5, my - oh * 0.5, 5, oh * 0.5, P.ink("wood", 2))
        s.p(blob(ox, my - oh * 0.8, oh * 0.62, oh * 0.42, random.Random(sd), n=8, jitter=0.12), P.ink("broadleaf", 2))
    # the fortress: tan granite walls with a lit front and shaded side, the basilica's grey lead roof, the
    # dark-orange tiled north wing, the white bell tower and the minaret
    wall, wall_sh = P.ink("stone", 1), P.ink("stone", 2)
    s.rect(mx, my - 58, 190, 58, wall)
    s.rect(mx + (150 if lt < 0 else 0), my - 58, 40, 58, wall_sh)
    # the wall top in three broad steps (battlements as masses, never a comb) and two corner buttresses
    s.rect(mx - 4, my - 64, 70, 8, wall)
    s.rect(mx + 120, my - 64, 74, 8, wall)
    for bx_ in (mx - 6, mx + 182):
        s.p(g.path([(bx_, my), (bx_ + 14, my), (bx_ + 12, my - 66), (bx_ + 2, my - 66)]), wall_sh if bx_ > mx else wall)
    s.p(g.path([(mx + 44, my - 58), (mx + 132, my - 58), (mx + 122, my - 78), (mx + 54, my - 78)]), P.ink("slate", 0))
    s.p(g.path([(mx + 12, my - 58), (mx + 44, my - 58), (mx + 40, my - 70), (mx + 16, my - 70)]), P.ink("roof", 1))
    s.rect(mx + 134, my - 108, 16, 50, P.ink("wall", 0))
    s.rect(mx + (142 if lt < 0 else 134), my - 108, 8, 50, P.ink("wall", 2))
    s.p(g.path([(mx + 132, my - 108), (mx + 152, my - 108), (mx + 142, my - 124)]), P.ink("wall", 1))
    s.rect(mx + 92, my - 112, 8, 34, P.ink("wall", 0))
    s.p(g.path([(mx + 90, my - 112), (mx + 102, my - 112), (mx + 96, my - 126)]), P.ink("wall", 1))
    s.rect(mx + 80, my - 22, 14, 22, P["win"])  # the gate
    s.add("</g>")
    if night:
        with g.mark(s, "monastery-lights", "lights"):
            s.add(f'<g transform="{MTF}">')
            for (lx, ly) in [(mx + 30, my - 40), (mx + 100, my - 40), (mx + 160, my - 36), (mx + 142, my - 96)]:
                g.lamp(s, P, lx, ly)
            s.add("</g>")

    # ---- the foreground: pink granite slabs and boulders of Jebel ed-Deir, broom bushes, camels and Bedouin
    near = [(x, 900 - 0.05 * (x - 800) + 16 * math.sin(x / 110.0)) for x in range(-10, 1660, 16)]
    s.p(g.path(near + [(1660, 1030), (-10, 1030)]), P.ink("rock", 1))
    # broad exfoliation slabs with a lit top plane and a shaded front (few, big, unequal)
    for k, (bx, by, bw, bh) in enumerate([(-20, 900, 300, 60), (230, 930, 220, 44), (1300, 890, 360, 64),
                                          (1080, 950, 180, 36)]):
        v = g.vary(k + 90)
        top_d = [(bx, by), (bx + bw * 0.2, by - bh * 0.8 * v["k"]), (bx + bw * 0.75, by - bh * v["k"]), (bx + bw, by - 4)]
        s.p(smooth_path(top_d + [(bx + bw, 1030), (bx, 1030)]), P.ink("rock", 1))
    for k, (bx, by, r) in enumerate([(470, 940, 26), (980, 968, 20), (1250, 920, 30),
                                     # c3 polish: framing boulder heaps of Jebel ed-Deir granite at both corners
                                     (40, 960, 86), (150, 990, 62), (-30, 1010, 70), (230, 1010, 40),
                                     (1560, 950, 92), (1440, 990, 64), (1650, 1000, 70), (1360, 1012, 38)]):
        g.boulder(s, bx, by, r, P.ink("rock", 0), P.ink("rock", 2), seed=k + 5, light=lt)
    # broom (Retama): whippy grey-green sprays rising from a contact shadow (c5: smooth lens pads read as cushions)
    for k, (rx, ry, rw) in enumerate([(150, 862, 64), (1590, 850, 70), (760, 930, 50)]):
        v = g.vary(k + 120)
        gg = v["g"]
        s.p(g.path([(rx - rw * 0.45, ry + 2), (rx + rw * 0.5, ry + 1), (rx + rw * 0.35, ry + 7), (rx - rw * 0.3, ry + 7)]),
            P.ink("rock", 3))
        n_ = 7
        for q in range(n_):
            a = -0.9 + 1.8 * q / (n_ - 1) + gg.uniform(-0.12, 0.12)
            L = rw * gg.uniform(0.55, 0.9) * (1 - 0.35 * abs(a))
            bx0 = rx + a * rw * 0.18
            tx_, ty_ = bx0 + math.sin(a) * L, ry - math.cos(a) * L
            ink = P.ink("hill", 1) if (a * lt > 0) == (lt < 0) else (P.ink("conifer", 1) if not night else P.ink("hill", 2))
            s.p(g.path([(bx0 - 4, ry), (bx0 + 4, ry), (tx_ + 1.5, ty_), (tx_ - 1.5, ty_)]), ink)
    # a Bedouin leading two camels along the path across the slabs
    with g.mark(s, "camels", "animals"):
        for k, (qx, qy, sc) in enumerate([(820, 920, 1.0), (920, 914, 0.92)]):
            cam_ink = P.ink("wood", 1) if not night else P.ink("earth", 3)
            pts = [(-38, -40), (-30, -58), (-14, -64), (-2, -54), (6, -64), (18, -60), (24, -48), (34, -56), (40, -76),
                   (48, -82), (58, -78), (54, -70), (46, -66), (40, -44), (28, -36), (26, 0), (20, 0), (16, -32),
                   (-18, -32), (-22, 0), (-28, 0), (-30, -34)]
            s.p(g.path([(qx + x * sc * lt * -1, qy + y * sc) for x, y in pts]), cam_ink)
            # a red saddle blanket
            s.p(g.path([(qx + x * sc * -lt, qy + y * sc) for x, y in [(-14, -64), (-2, -56), (6, -64), (8, -46),
                                                                        (-16, -46)]]), P["flag_red"])
    with g.mark(s, "bedouin", "people"):
        bx_, by_ = 760 if lt < 0 else 980, 922
        s.p(g.path([(bx_ - 10, by_), (bx_ - 7, by_ - 44), (bx_ + 7, by_ - 44), (bx_ + 10, by_)]),
            P.ink("wall", 0) if not night else P.ink("wall", 2))
        s.p(g.path([(bx_ - 8, by_ - 44), (bx_ - 7, by_ - 56), (bx_ + 7, by_ - 56), (bx_ + 8, by_ - 44)]), P.deep("rock"))
        s.circle(bx_, by_ - 52, 5.5, P.ink("wood", 1))
        s.p(g.path([(bx_ - 7, by_ - 56), (bx_ + 7, by_ - 56), (bx_ + 6, by_ - 62), (bx_ - 6, by_ - 62)]),
            P.ink("wall", 0) if not night else P.ink("wall", 2))
    # the Egyptian flag at the monastery's guard post
    with g.mark(s, "flag", "flags"):
        fx, fy = 1520, 690
        s.rect(fx - 2, fy, 4, 100, P.deep("rock"))
        for k, col in enumerate([P["flag_red"], P["flag_white"], "#1a1a1a"]):
            s.rect(fx + 2, fy + k * 14, 60, 14, col)
        s.rect(fx + 28, fy + 17, 8, 8, P["flag_yellow"])
    if not night:
        g.birds(s, P, [(780, 360), (812, 346), (836, 366)], name="ravens")
    return s.text()


if __name__ == "__main__":
    if not os.environ.get("GA_OUT"):
        sys.exit("export GA_OUT=/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age first")
    g.render_set(build, PEAK, hours=("noon", "night", "dawn"), wall_mode="dawn", layers=True)
