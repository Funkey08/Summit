"""Manaslu (8,163 m, Nepal) from Lho village in Nubri, as a golden-age travel poster (galib + STYLE.md).

Run: export GA_OUT=/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age
     nice uv run --with numpy --with pillow --with skia-python python manaslu.py
References (references/manaslu/): notes.md (Lho 3,162 m looking az 260; the east face as a huge, broad snow
pyramid climbing steadily to a small, sharp DOUBLE summit; the right skyline falling in a long glaciated ridge
toward Manaslu North; a dark rock foothill and forested ridges framing it); ref-1 (the twin tips, the snow
pyramid, grey rock ribs on the lower right face, the dark foothill in front, black forest at the sides); ref-2
(Lho: grey dry-stone houses, blue tin roofs, prayer-flag strings, Ribung Gompa on its forested hill with the peak
behind, potato/onion beds); _culture/notes.md (Nubri flat-roofed stone houses with firewood on the roofs, the
white-and-gold gateway stupa, chortens, mani walls, prayer-flag poles, blue pine/fir/larch gold in October, yaks,
dzo, mule trains with bells; NOT Alpine cottages, NOT Everest's Khumbu or Ama Dablam's Pangboche).
Moving elements are marked: cloud, birds, flags, darchor, mules, yaks, smoke, lights, stars.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import galib as g  # noqa: E402

PEAK = "manaslu"
# hand-traced skyline from ref-1 (summit tips at 47 % and 54.5 % of the photo, mapped by the main tip + one
# scale): the main (left) tip and a slightly lower second tip close beside it, a shorter left ridge, a long right
# ridge to the shoulder of Manaslu North at the right edge
PROFILE = [(-10, 640), (120, 600), (260, 560), (420, 520), (560, 460), (680, 390), (790, 318), (880, 262), (930, 226),
           (960, 204), (972, 196), (984, 204), (1002, 224), (1018, 218), (1034, 206), (1046, 212), (1070, 236),
           (1130, 282), (1210, 340), (1300, 398), (1380, 444), (1440, 470), (1490, 474), (1540, 456), (1610, 446)]
SX, SY = 972, 196
g.species("larch", g.conifer, "larch", w=0.30)   # Himalayan larch in its own October gold ramp
g.species("walnut", g.broadleaf, "conifer", crown=0.8)  # walnut by the houses, in the forest greens (no extra ink)
g.culture_kit("nubri", roof="flat", wall="stone", roofk="slate", eave=0.06, side=0.42, wins=1)  # Nubri dry-stone, small windows


def top(x):
    for (xa, ya), (xb, yb) in zip(PROFILE, PROFILE[1:]):
        if xa <= x <= xb:
            return ya + (yb - ya) * (x - xa) / (xb - xa)
    return PROFILE[0][1] if x < PROFILE[0][0] else PROFILE[-1][1]


LARCH = {"noon": ["#e8b84a", "#c8923a", "#9a6a30", "#6e4a26"], "dawn": ["#e8a060", "#c07a52", "#8e5a48", "#62403e"],
         "dusk": ["#eca054", "#c47a4a", "#925842", "#663e3a"], "night": ["#3a3658", "#2c2a4c", "#201e40", "#161634"]}
POTATO = {"noon": ["#8aa858", "#6a8a44"], "dawn": ["#8a8064", "#6a6458"], "dusk": ["#8e8060", "#6c6254"],
          "night": ["#262c58", "#1e244c"]}
BARLEY = {"noon": ["#dcc07a", "#c0a05a"], "dawn": ["#dca888", "#b88a76"], "dusk": ["#e0a87a", "#bc8a6a"],
          "night": ["#34345e", "#2a2a52"]}
# Lho's blue corrugated-tin roofs (ref-2): the roof ramp for flat-roofed houses and lodges alike
TIN = {"noon": ["#6a9ad0", "#4a7ab8", "#36609a", "#284a78"], "dawn": ["#8a8ab8", "#6a6aa0", "#4e4e86", "#38386a"],
       "dusk": ["#8e88b0", "#6e6898", "#524c80", "#3a3664"], "night": ["#3a4278", "#2c3466", "#222856", "#181e46"]}


def build(mode, W, H):
    P = g.palette(mode, larch=LARCH[mode], slate=TIN[mode], stone=(["#a8a49c", "#8a867e", "#64605a", "#46423e"] if mode == "noon" else None)
                  or g.palette(mode)["stone"])
    s = g.Svg(W, H)
    lt = -1 if P["light"] == "left" else 1
    sd = -lt
    night = P.night
    g.sky(s, P, horizon=700)
    mx, my = 1400, 150
    if night:
        g.night_sky(s, P, seed=31, n=220, ymax=560, avoid=lambda x, y: math.hypot(x - mx, y - my) < 90 or y > top(x) - 10)
        g.glow(s, mx, my, 96, P["moon"], a0=0.16, steps=3)
        g.moon(s, P, mx, my, 32, crescent=False, halo=False)
    else:
        g.cloud(s, P, 1330, 150, 260, 54, 11, "cloud", light=lt, tone=1)
        g.cloud(s, P, 560, 250, 200, 40, 5, "cloud-west", light=lt, tone=1)

    # ---- Manaslu: a broad snow pyramid. Lit west-flank face, one broad shade face right of the summit fall line
    # with a stepped (spur) edge, grey rock ribs only on the steep lower right face, a hanging glacier front.
    sky_line = [(x, top(x)) for x in range(-10, 1621, 4)]
    body = sky_line + [(1620, 780), (-10, 780)]
    s.p(g.path(body), P.ink("snow", 1))
    hc = s.clip(g.path(body))
    s.add(f'<g clip-path="url(#{hc})">')
    # lit face: from the main tip down the left ridge, its right edge the summit fall line
    lit = [(x, top(x)) for x in range(-10, SX + 1, 8)] + [(SX + 10, 240), (SX + 40, 320), (SX + 30, 420), (SX + 70, 520),
                                                          (SX + 50, 640), (SX + 90, 780), (-10, 780)]
    s.p(g.path(lit if sd > 0 else [(2 * SX - x, y) for x, y in lit]), P.ink("snow", 0))
    # the shade face's spurs: two lit ribs of snow running down-right from the second tip (asymmetric shoulders)
    for (x0, y0, pts) in [(1034, 206, [(1060, 250), (1120, 330), (1150, 420), (1210, 520), (1180, 524), (1110, 430), (1080, 334), (1040, 250)]),
                          (1130, 282, [(1170, 330), (1260, 420), (1300, 500), (1270, 504), (1220, 430), (1150, 340)])]:
        s.p(g.path([(x0, y0)] + pts), P.ink("snow", 0))
    # deep shade in the couloirs between the spurs
    s.p(g.path([(1046, 212), (1070, 236), (1090, 300), (1060, 390), (1100, 470), (1060, 470), (1030, 380), (1052, 300)]), P.ink("snow", 2))
    # the lit west flank: one broad spur face in light shade, cut at the skyline, its foot hidden by the forest
    s.p(g.path([(700, top(700) - 2), (790, top(790) - 2), (820, 420), (800, 520), (840, 640), (700, 640), (690, 520), (720, 430)]),
        P.ink("snow", 1))
    # a second, lower west spur: its shaded flank widens down to the forest (blunt foot hidden by the trees)
    s.p(g.path([(380, top(380) - 2), (470, top(470) - 2), (500, 560), (560, 640), (400, 660), (410, 600), (380, 560)]),
        P.ink("snow", 1))
    # grey rock on the lower right face (ref-1): broad buttresses rising from below the forest line (feet hidden),
    # each with a long gentle shoulder and a short drop, a lit face toward the light; snow between them
    for (bx, by, bw) in [(1190, 640, 190), (1350, 664, 140), (1470, 690, 160)]:
        s.p(g.path([(bx - bw * 0.6, 800), (bx - bw * 0.5, by + 60), (bx - bw * 0.1, by + 10), (bx + bw * 0.1, by),
                    (bx + bw * 0.5, by + 50), (bx + bw * 0.6, 800)]), P.ink("rock", 1))
        s.p(g.path([(bx - bw * 0.6, 800), (bx - bw * 0.5, by + 60), (bx - bw * 0.1, by + 10), (bx + bw * 0.1, by),
                    (bx, by + 80), (bx - bw * 0.2, 800)]), P.ink("stone", 1))
    s.add("</g>")

    # ---- the dark rock foothill in front of the face (ref-1), lit west face, shaded east face
    fh = [(520, 780), (600, 660), (700, 600), (780, 572), (830, 580), (880, 560), (940, 572), (1040, 620), (1160, 700), (1240, 780)]
    s.p(g.path(fh), P.ink("rock", 2))
    s.p(g.path([(520, 780), (600, 660), (700, 600), (780, 572), (800, 640), (760, 700), (740, 780)]), P.ink("rock", 1))
    # ---- forested ridges framing both sides: blue pine and fir, golden larch stands (October)
    left_top = lambda x: 560 + 0.22 * x + 18 * math.sin(x / 70.0)  # noqa: E731
    right_top = lambda x: 690 - 0.18 * (x - 1100) + 10 * math.sin(x / 50.0)  # noqa: E731
    g.forest_band(s, P, 1060, 1620, right_top, lambda x: 1030, seed=12, step=1, light=lt, gullies=0, width=(18, 26), height=(18, 34), gap=(30, 80), lit_min=26)
    g.forest_band(s, P, -10, 640, left_top, lambda x: 1030, seed=4, step=1, light=lt, gullies=0, width=(18, 26), height=(18, 34), gap=(30, 80), lit_min=26)
    for (cx, cy, n) in [(140, 650, 3), (1440, 690, 3)]:  # larch stands at the forest edge, crowns overlapping
        for k in range(n):
            g.tree(s, P, "larch", cx + (k - n / 2) * 22, cy + 40 + (k % 2) * 10, 52 + (k * 7) % 16, step=0)
    # Ribung Gompa on its forested hill just west of the village, the peak behind (ref-2): the hero landmark
    hill = [(560, 800), (640, 740), (720, 716), (800, 720), (880, 760), (920, 800)]
    s.p(g.smooth_path(hill + [(920, 820), (560, 820)]), P.ink("conifer", 1))
    for k, x in enumerate(range(590, 900, 52)):
        yy = 800 - 70 * math.sin(math.pi * (x - 560) / 360)
        if 690 < x < 790:
            continue
        g.tree(s, P, "fir", x, yy + 14, 34 + (k % 3) * 6, step=1)
    glights = g.gompa(s, P, 690, 726, 84, seed=3)
    g.chorten(s, P, 790, 726, 26)
    g.prayer_flags(s, P, (690, 690), (640, 744), sag=0.06, size=9, name="gompa-flags")

    # ---- Lho on its terraces: potato and barley fields in dry-stone walls first, then the houses in clusters
    ter = [796, 838, 884, 936, 1000]
    gt = random.Random(21)
    s.p(g.path([(-10, 790), (1620, 790), (1620, 1040), (-10, 1040)]), P.ink("meadow", 2))

    def tedge(ti, x):  # each terrace edge curves with the hillside, never a ruled line across the frame
        return ter[ti] + 12 * math.sin((x + ti * 170) / 240.0) - 0.025 * (x - 800)
    for ti in range(len(ter) - 1):
        x = -10 + gt.uniform(0, 60)
        while x < 1620:
            w = gt.uniform(240, 420) * (1 + ti * 0.3)
            potato = (int(x / 97) + ti) % 3 != 0 or ti == 3
            ink = [P.ink("meadow", 1), P.ink("meadow", 2)] if potato else [P.ink("earth", 0), P.ink("earth", 1)]
            xs = [x + w * u / 6 for u in range(7)]
            s.p(g.path([(xx, tedge(ti, xx) + 2) for xx in xs] + [(xx, tedge(ti + 1, xx) - 2) for xx in xs[::-1]]), ink[0])
            if False:  # potato ridges dropped: their tips were sub-grain slivers
                for r in (0.35, 0.7):
                    s.p(g.path([(xx, tedge(ti, xx) + (tedge(ti + 1, xx) - tedge(ti, xx)) * r) for xx in xs[1:-1]] +
                               [(xx, tedge(ti, xx) + (tedge(ti + 1, xx) - tedge(ti, xx)) * r + 5 + ti) for xx in xs[-2:0:-1]]), ink[1])
            x += w + gt.uniform(6, 14)
        # the terrace riser: a dry-stone wall following the edge, broken where a path climbs (two tones)
        x = -10 if ti < 3 else 99999  # no riser across the calm foot
        while x < 1620:
            ln = gt.uniform(480, 900)
            xs = [x + ln * u / 10 for u in range(11)]
            th = 7 + ti * 2.0
            s.p(g.path([(xx, tedge(ti, xx) - 2) for xx in xs] + [(xx, tedge(ti, xx) + th) for xx in xs[::-1]]), P.ink("stone", 2))
            s.p(g.path([(xx, tedge(ti, xx) - 2) for xx in xs] + [(xx, tedge(ti, xx) + th * 0.5 + 1) for xx in xs[::-1]]), P.ink("stone", 1))
            x += ln + gt.uniform(26, 50)
    lights = g.settlement(s, P, "nubri", [dict(y=800, x0=860, x1=1260, w=40, n=5, centre=1040),
                                                 dict(y=842, x0=980, x1=1400, w=46, n=4, centre=1200)],
                          seed=19, tree_kind="walnut", lanes=False)
    # lodges with blue tin roofs (ref-2) and firewood stacked on the flat roofs
    for (hx, hy, hw) in [(1300, 888, 54), (1380, 890, 48)]:
        lights += g.house(s, P, hx, hy, hw, hw * 0.5, roof="gable", wall="stone", roofk="slate", pitch=0.3, eave=0.14, side=0.4, seed=hx)
    for (fx, fy, fw) in [(900, 776, 22), (1090, 770, 26)]:
        s.p(g.path([(fx, fy), (fx + fw, fy), (fx + fw - 2, fy - 7), (fx + 2, fy - 7)]), P.ink("wood", 1))
    # the white-and-gold gateway stupa at the village edge, a mani wall and a tall prayer-flag pole (darchor)
    g.stupa(s, P, 1500, 960, 120)
    mw0, mw1, my0 = 560, 960, 900
    s.p(g.path([(mw0, my0), (mw0 + 8, my0 - 34), (mw1 - 10, my0 - 34), (mw1, my0)]), P.ink("stone", 1))
    s.p(g.path([(mw0 + 8, my0 - 34), (mw0 + 24, my0 - 42), (mw1 - 2, my0 - 42), (mw1 - 10, my0 - 34)]), P.ink("stone", 0))
    s.p(g.path([(mw1 - 10, my0 - 34), (mw1 - 2, my0 - 42), (mw1 + 12, my0 - 10), (mw1 + 12, my0 + 2), (mw1, my0)]), P.ink("stone", 2))
    gm = random.Random(2)
    x = mw0 + 28
    while x < mw1 - 30:  # carved mani stones set along the top, one lit band of script each
        sw, sh = gm.uniform(34, 46), gm.uniform(12, 16)
        s.p(g.path([(x, my0 - 40), (x + 2, my0 - 40 - sh), (x + sw - 2, my0 - 40 - sh * 0.9), (x + sw, my0 - 40)]), P.ink("wall", 0))
        s.p(g.path([(x + 4, my0 - 40 - sh * 0.55), (x + sw - 4, my0 - 40 - sh * 0.55), (x + sw - 4, my0 - 40 - sh * 0.55 + 5),
                    (x + 4, my0 - 40 - sh * 0.55 + 5)]), "#8e2a2a" if not night else P.ink("wall", 2))
        x += sw + gm.uniform(5, 10)
    s.p(g.path([(mw0 - 10, my0 + 2), (mw1 + 12, my0 + 2), (mw1 + 40, my0 + 12), (mw0, my0 + 12)]), P.ink("meadow", 3))
    s.rect(470, 760, 5, 236, P.ink("wood", 2))
    with g.mark(s, "darchor", "flags"):  # one long white prayer banner down the pole, a narrow coloured hem
        hem = "#2f62c4" if not night else "#24306a"
        cloth = P.ink("wall", 0)
        s.p(g.path([(475, 766), (506, 772), (502, 900), (475, 904)]), cloth)
        s.p(g.path([(500, 771), (506, 772), (502, 900), (497, 900)]), hem)
    g.prayer_flags(s, P, (472, 764), (600, 800), sag=0.05, size=10, name="village-flags")
    # a mule train with bells on the trail and a Nubri woman in a chuba; yaks and dzo at the field edge
    with g.mark(s, "mules", "animals"):  # pack mules: barrel body, low head, long ears, a load on each side
        for k, (x, y) in enumerate([(1010, 884), (1064, 888), (1118, 892)]):
            mk, ml = P.ink("wood", 2), P.ink("wood", 1)
            s.p(g.smooth_path([(x - 16, y - 12), (x - 12, y - 22), (x + 10, y - 23), (x + 16, y - 16), (x + 12, y - 10), (x - 12, y - 9)]), mk)
            s.p(g.path([(x + 12, y - 20), (x + 22, y - 18), (x + 27, y - 10), (x + 23, y - 7), (x + 15, y - 12)]), mk)  # neck + head
            s.p(g.path([(x + 16, y - 18), (x + 19, y - 30), (x + 23, y - 18)]), mk)  # ears
            for lx in (-12, -7, 7, 12):
                s.rect(x + lx - 2.6, y - 12, 5.2, 12, mk)
            s.p(g.path([(x - 12, y - 23), (x + 8, y - 24), (x + 10, y - 14), (x - 12, y - 13)]), "#8e2a2a" if not night else P.ink("wall", 2))
            s.rect(x - 12, y - 30, 20, 7, ml)  # the load lashed on top
        g.person(s, P, 1168, 894, 40, coat="#8e2a2a" if not night else P.ink("rock", 2), pack=False, light=lt)
    with g.mark(s, "yaks", "animals"):  # Nubri yaks: humped shaggy body, a hair skirt to the knees, pale horns
        ink, hi, horn = P.ink("wood", 3), P.ink("wood", 1), P.ink("wall", 1)
        for (x, y, k, f) in [(100, 1004, 2.3, 1), (200, 1014, 2.0, -1), (1420, 1010, 1.9, -1)]:
            body = [(x - 18 * k, y - 4 * k), (x - 16 * k, y - 13 * k), (x - 6 * k, y - 15 * k), (x + 6 * k, y - 17 * k),
                    (x + 12 * k, y - 13 * k), (x + 16 * k, y - 8 * k), (x + 13 * k, y - 2 * k), (x - 14 * k, y - 1 * k)]
            fr = [(x - 15 * k, y - 4 * k)] + [(x - 15 * k + 28 * k * j / 6, y + (1.6 if j % 2 else 0.3) * k) for j in range(7)] + \
                 [(x + 13 * k, y - 3 * k)]
            hd = [(x + 14 * k, y - 12 * k), (x + 19 * k, y - 11 * k), (x + 21 * k, y - 5 * k), (x + 17 * k, y - 4 * k), (x + 13 * k, y - 7 * k)]
            bk = [(x - 6 * k, y - 15 * k), (x + 6 * k, y - 17 * k), (x + 10 * k, y - 14 * k), (x, y - 12.5 * k)]
            hn = [(x + 16 * k, y - 12 * k), (x + 20 * k, y - 17 * k), (x + 18 * k, y - 11.5 * k)]
            for pts, col in ((body, ink), (fr, ink), (hd, ink), (bk, hi), (hn, horn)):
                s.p(g.path([(x + f * (px - x), py) for px, py in pts]), col)
            for lx in (-12, -6, 6, 11):
                s.rect(x + f * lx * k - 1.4 * k, y - 2 * k, 2.8 * k, 5 * k, ink)
    # (no chimney smoke: its translucent puffs over the forest added an off-palette ink)
    if not night:
        g.birds(s, P, [(1150, 250), (1176, 238), (1200, 256)], s=8)
    else:
        with g.mark(s, "lamps", "lights"):
            for (lx, ly) in lights[:10] + glights[:3]:
                g.glow(s, lx, ly, 12, P["glow"], a0=0.3, steps=2)
            g.glow(s, 1500, 956, 30, P["glow"], a0=0.2, steps=3)  # butter lamps at the stupa plinth
            g.lamp(s, P, 1500, 956, glow=False)
    return s.text()


if __name__ == "__main__":
    if not os.environ.get("GA_OUT"):
        sys.exit("export GA_OUT=/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age first")
    g.render_set(build, PEAK, hours=("noon", "night"), wall_mode="noon", out=os.environ["GA_OUT"], layers=True)
