"""Kilimanjaro (Kibo) from the edge of Moshi, as a golden-age travel poster, rebuilt to the Matterhorn standard
(art/golden-age-kilimanjaro, 2026-12-29): Kibo as a broad flat-topped dome in big angular planes with a thin broken
ice rim and three glacier tongues; a calm heath band (room for a cloud belt later), the dark forest ramp; one life
cluster (the edge of Moshi: houses, a church, the Tanzanian flag, one flame tree) on a green shelf; a dala-dala on
the red road at the right; one dark Chagga home-garden mass framing the left.

Run: GA_OUT=... nice uv run --with numpy --with pillow --with skia-python python kilimanjaro.py
"""
import math
import random
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
import galib  # noqa: E402
from s3marks import mopen, mclose  # noqa: E402
from poster import (Svg, path, smooth_path, stars, render_all)  # noqa: E402
import matterhorn_anim as MA  # noqa: E402  (read-only: smoke ribbon)
import kilimanjaro_kit as KK  # noqa: E402
import kilimanjaro_anim as KN  # noqa: E402

# ---- the animation contract (export_anim_look.py)
FRAME = (1.0, 512)          # the design is laid out in the app view itself (crest centre at x ~0.6)
ANIM = {}
LOOP = 36.0
PROBE = set()
FRAMES = {"tz-flag": (12, 10), "cook-smoke": (24, 10)}
ROAD_Y = 806.0                       # the red road on the right of the plain (wheels on this line)
K_C, CX, CY = 1.3, 380.0, 800.0      # the life cluster's scale about its left foot (see build)


def road_y(x):
    return ROAD_Y + (x - 900) * 0.012


THICKET_DX = 84.0                    # the thorn thicket's offset from its drawn shape (right of the cluster)
DALA_X = 1352.0                      # the still: the minibus's rear end
DALA_SPAN = (1196.0, 1650.0)         # rear end: hidden behind the thorn thicket -> past the right edge
VEHICLES = {"dala-dala": {"still": (DALA_X, road_y(DALA_X)), "start": (DALA_SPAN[0], road_y(DALA_SPAN[0])),
                          "end": (DALA_SPAN[1], road_y(DALA_SPAN[1])), "period": 36.0, "mirror_y": None}}
# swaying things: the corner grass tufts and the framing bananas (small sideways bob)
TUFTS = [("tuft-l", 380, 1006, 40), ("tuft-r1", 1310, 992, 46), ("tuft-r2", 1552, 1010, 56)]
BANANAS = [("banana-0", 62, 1060, 440, 1), ("banana-1", 214, 1050, 350, 2), ("banana-2", 302, 1040, 236, 3)]
MOTION = {}
for _k, (_n, _x, _y, _h) in enumerate(TUFTS):
    MOTION[_n] = {"type": "bob", "ax": 1.2, "ay": 0, "period": (3.6, 4.5, 6.0)[_k], "phase": round(0.31 * _k, 3)}
for _k, (_n, _x, _y, _h, _sd) in enumerate(BANANAS):
    MOTION[_n] = {"type": "bob", "ax": 1.6, "ay": 0.4, "period": (6.0, 7.2, 4.5)[_k], "phase": round(0.27 * _k, 3)}
MOTION["town-lights"] = {"type": "twinkle", "period": 6.0, "phase": 0.0}


# ---- Kibo's skyline: a long gentle west flank, a long almost level crest, a steeper east fall to the Saddle
SKY_PTS = [(-20, 560), (120, 524), (260, 480), (380, 428), (470, 378), (540, 332), (592, 296), (632, 268), (668, 250),
           (712, 240), (780, 233), (900, 228), (980, 224), (1030, 223), (1080, 225), (1160, 228), (1226, 234),
           (1268, 244), (1300, 260), (1340, 288), (1392, 330), (1446, 368), (1500, 394), (1560, 406), (1620, 410)]


def sky_y(x):
    for (ax, ay), (bx, by) in zip(SKY_PTS, SKY_PTS[1:]):
        if ax <= x <= bx:
            return ay + (by - ay) * (x - ax) / (bx - ax)
    return SKY_PTS[-1][1]


def build(mode, W, H):
    I = KK.KI[mode]
    S = I["season"]
    night = mode == "night"
    lt = 1 if night else -1          # light from the left by day, moonlight from the right at night
    s = Svg(W, H)
    s.rect(0, 0, W, H, s.vgrad(I["sky"], 0, 600))
    if night:
        moon = (1476, 176)
        with galib.mark(s, "stars", "stars"):
            stars(s, random.Random(13), 200, 520, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 60
                  or (x < 640 and y < 360 and int(x * 7 + y * 13) % 4 != 0) or y > sky_y(x) - 34)
        galib.moon(s, {"moon": "#fbf3d6"}, *moon, r=20, phase=0.28, tilt=150)

    # ---------------------------------------------------------------- Kibo
    dome = smooth_path(SKY_PTS, close=False) + " L1620,620 L-20,620 Z"
    dc = s.clip(dome)
    s.add(f'<g clip-path="url(#{dc})">')
    L_, Sh = I["lit"], I["shade"]
    west = L_ if not night else (Sh[0], Sh[1], L_[3], Sh[2])
    east = Sh if not night else (L_[1], L_[2], L_[3])
    s.p(dome, west[1])
    # upper west face under the rim: the palest plane, cut in steps by the spurs
    # (its top runs above the skyline, so the clip gives a clean crest with no darker sliver under the rim)
    s.p(path([(500, 384), (560, 300), (620, 200), (900, 190), (1000, 190), (990, 214), (960, 262), (900, 300),
              (840, 318), (760, 352), (680, 380), (600, 396), (540, 404)]), west[0])
    # the south face proper turns a little away: a mid plane between the west face and the east ridge
    s.p(path([(940, 270), (984, 200), (1150, 196), (1150, 224), (1164, 300), (1190, 360), (1208, 420), (1228, 476),
              (1252, 560), (1252, 640), (1010, 640), (1000, 520), (972, 430), (956, 340)]), west[2])
    # the lower west flank: the darker blue-black lava plane
    # (the lower west lava plane is drawn after the grooves, so a groove never reads paler than the lava)
    lava = path([(-20, 520), (200, 468), (360, 430), (470, 452), (620, 470), (760, 500), (900, 530), (1010, 560),
                 (1010, 640), (-20, 640)])
    # east: the shade face from a kinked edge off the crest, and a darker lower plane toward the Saddle
    s.p(path([(1150, 222), (1164, 300), (1190, 360), (1208, 420), (1228, 476), (1252, 560), (1640, 560), (1640, 200)]),
        east[0])
    s.p(path([(1208, 420), (1290, 384), (1390, 386), (1500, 416), (1640, 426), (1640, 640), (1252, 640), (1228, 476)]),
        east[1])
    # broad barranco grooves: narrow under the rim, broadening downward, darker than their plane (no streaks)
    # each runs down the dome's fall line (leaning outward on the flanks) and its foot is hidden in the heath band
    for (x0, y0, lean, w1, ink) in [(812, 322, -0.42, 52, "w"), (668, 384, -0.62, 44, "w")]:
        y1 = 600
        x1 = x0 + lean * (y1 - y0)
        xm, ym = x0 + lean * (y1 - y0) * 0.45, y0 + (y1 - y0) * 0.45
        col = (I["groove"] if not night else Sh[2]) if ink == "w" else (I["groove_sh"] if not night else L_[3])
        # a blunt top (no needle tip), broadening downward
        s.p(path([(x0 - 8, y0 - 2), (x0 + 9, y0 + 2), (xm + w1 * 0.5, ym), (x1 + w1 * 0.55, y1), (x1 - w1 * 0.5, y1),
                  (xm - w1 * 0.45, ym + 6), (x0 - 9, y0 + 6)]), col)
    s.p(lava, west[3])
    # the east face's one barranco: a broad groove plane (narrow under the shoulder, widening to the heath), not a streak
    s.p(path([(1236, 286), (1252, 290), (1330, 400), (1404, 560), (1270, 560), (1250, 420)]),
        I["groove_sh"] if not night else L_[3])
    # ---- the ice: a thin broken rim line and three blunt glacier tongues (Decken, Kersten, Heim) hanging diagonally
    # down-left from the rim on the south face; the shoulders and the east side bare
    ice, ice_sh = I["ice"], I["ice_sh"]
    for (xa, xb, th) in [(712, 760, 3.0), (776, 884, 4.6), (900, 1000, 5.2), (1018, 1076, 4.4), (1094, 1146, 3.4)]:
        top = [(x, sky_y(x) - 1.5) for x in range(int(xa), int(xb) + 1, 6)] + [(xb, sky_y(xb) - 1.5)]
        bot = [(x, y + th * (1 - 0.5 * abs(2 * (x - xa) / (xb - xa) - 1) ** 3)) for x, y in top[::-1]]
        s.p(path(top + bot), I["ice_rim"])
    # unequal tongues with clear rock between (>= 45 units at the rim): a mid one, a short narrow one, a long broad
    # one; each flares into the rim (an ice field, not a tooth), leans down-left along the face and ends in a blunt
    # rounded foot; the lit face toward the light, a pale-blue shade face taking the other half
    for (xt, ln, wt, wf, lean, sd) in [(806, 58, 54, 40, 0.85, 1), (914, 30, 34, 28, 0.6, 2),
                                       (1036, 80, 64, 44, 0.75, 3)][:S["ice"]["tongues"]]:
        yt = sky_y(xt)

        def at(u, v, xt=xt, yt=yt, ln=ln, wt=wt, wf=wf, lean=lean):   # u along (0 rim .. 1 foot), v across (-1 .. 1)
            w = (wf + (wt * 1.4 - wf) * max(0.0, 1 - u) ** 1.8) / 2
            return (xt - lean * ln * u + v * w, yt + ln * u + v * w * 0.3 * min(1.0, max(0.0, u) * 3))
        left = [at(0, -1.0), at(0.18, -1.0), at(0.5, -1.0), at(0.84, -1.0)]
        foot = [at(0.96, -0.8), at(1.02, -0.35), at(1.02, 0.2), at(0.96, 0.7)]
        right = [at(0.84, 1.0), at(0.5, 1.0), at(0.18, 1.0), at(0, 1.0)]
        tl_, tr_ = at(0, -1.0)[0], at(0, 1.0)[0]     # the root sits on the rim itself (no wing under it)
        s.p(path([(tl_, sky_y(tl_) - 2)] + left + foot + right + [(tr_, sky_y(tr_) - 2)]), ice)
        if not night:     # sun from the left: the right half in shade
            s.p(path([at(0, 0.05), at(0.5, 0.0), at(0.9, 0.05), at(1.02, 0.2), at(0.96, 0.7)] + right), ice_sh)
        else:             # moonlight from the right: the left half in shade
            s.p(path([at(0, -0.05), at(0.5, -0.1), at(0.9, -0.1), at(1.02, -0.35), at(0.96, -0.8)] + left[::-1]),
                ice_sh)
    s.add("</g>")

    # ---------------------------------------------------------------- the heath band (calm; a cloud belt may lie here)
    def rise(x, c=960.0, w=430.0):     # the moorland swells a little under the dome, so the dome stands on land
        return math.exp(-((x - c) / w) ** 2)
    hz = [(x, 550 - 30 * rise(x) + 5 * math.sin(x / 260.0 + 0.6) + 3 * math.sin(x / 130.0 + 1.3))
          for x in range(-40, 1661, 40)]
    s.p(smooth_path(hz, close=False) + " L1660,700 L-40,700 Z", I["heath"][0])
    hz2 = [(x, 574 - 14 * rise(x, 1000, 380) + 4 * math.sin(x / 190.0 + 2.0)) for x in range(-40, 1661, 40)]
    s.p(smooth_path(hz2, close=False) + " L1660,700 L-40,700 Z", I["heath"][1])

    # ---------------------------------------------------------------- the dark forest ramp: two banks + emergent stands
    KK.crown_run(s, -20, 1640, lambda x: 596 - 0.006 * (x - 800), 720, I["forest_far"][0], I["forest_far"][1], 31,
                 r=(8, 28), lt=lt, emergent=[(470, 20, 46), (1040, 18, 40), (1390, 22, 48)], swell=(330.0, 0.4))
    KK.crown_run(s, -20, 1640, lambda x: 632 - 0.004 * (x - 800), 720, I["forest_near"][0], I["forest_near"][1], 32,
                 r=(10, 40), lt=lt, emergent=[(1210, 22, 40)], swell=(260.0, 2.1))

    # ---------------------------------------------------------------- the plain: two long flat field planes
    pl = S["plain"]
    s.p(smooth_path([(-20, 672), (500, 664), (1100, 668), (1620, 676), (1620, H + 10), (-20, H + 10)]), pl[0])
    s.p(smooth_path([(-20, 760), (600, 748), (1200, 752), (1620, 764), (1620, H + 10), (-20, H + 10)]), pl[1])
    # one long field plane on the right of the plain (sugar cane / maize), crisp angled ends, no lens
    s.p(path([(1010, 712), (1620, 704), (1620, 736), (1046, 740)]), S["field"])
    s.p(path([(1236, 826), (1620, 822), (1620, 858), (1290, 862)]), S["field2"])
    # the foreground meadow: dry golden grass in three flat tones
    gr = S["grass"]
    s.p(smooth_path([(-20, 872), (500, 858), (1000, 862), (1620, 874)], close=False) + f" L1620,{H + 10} L-20,{H + 10} Z", gr[0])
    s.p(smooth_path([(-20, 930), (600, 918), (1100, 926), (1620, 938)], close=False) + f" L1620,{H + 10} L-20,{H + 10} Z", gr[1])
    s.p(smooth_path([(-20, 990), (700, 982), (1620, 996)], close=False) + f" L1620,{H + 10} L-20,{H + 10} Z", gr[2])

    # the red road at the right: from the cluster across the plain to the right edge
    xs = list(range(820, 1661, 20))
    s.p(path([(x, road_y(x) - 4.0) for x in xs] + [(x, road_y(x) + 4.4) for x in xs[::-1]]), I["road"][0])
    s.p(path([(x, road_y(x) + 1.8) for x in xs] + [(x, road_y(x) + 4.4) for x in xs[::-1]]), I["road"][1])

    # ---------------------------------------------------------------- the life cluster: the edge of Moshi on a shelf
    # The cluster is laid out in its own units and drawn scaled K_C about its left foot (CX, CY), so the houses sit at
    # the Matterhorn hamlet's size; marks (lights, flag, smoke) are drawn outside the scaled group at mapped points.
    def cpt(x, y):
        return (CX + K_C * (x - CX), CY + K_C * (y - CY))
    sh = S["shelf"]
    cl_open = f'<g transform="translate({CX},{CY}) scale({K_C}) translate({-CX},{-CY})">'
    s.add(cl_open)
    shelf = [(330, 812), (360, 782), (430, 760), (540, 748), (660, 746), (770, 752), (850, 770), (900, 800), (880, 816)]
    s.p(smooth_path(shelf), sh[0])
    s.p(smooth_path([(330, 812), (420, 796), (600, 790), (780, 794), (900, 806), (880, 818)]), sh[1])
    s.add("</g>")
    # the laterite track: from the bottom left, winding back to the cluster (one strip over meadow, plain and shelf)
    tp = [(470, H + 30), (520, 980), (606, 930), (664, 888), (656, 852), (636, 826), (618, 806), (612, 794)]
    KK.strip(s, [(x + 7, y + 3) for x, y in tp], 72, 7, I["track"][1])     # the shaded far edge
    KK.strip(s, tp, 70, 7, I["track"][0])
    s.add(cl_open)
    F3 = S["foliage"]
    gsh = I["house"]["ground_sh"]
    # trees behind the houses: mangoes, banana clumps and the one flame tree
    KK.mango(s, 448, 768, 70, F3, I["trunk"], 11, lt=lt)
    KK.mango(s, 830, 778, 58, F3, I["trunk"], 12, lt=lt)
    KK.flame_tree(s, 768, 766, 42, S["flame"], F3, I["trunk"], 13, lt=lt)
    for (bx, by, bh, sd) in [(522, 762, 34, 21), (546, 764, 28, 22), (590, 756, 26, 24)]:
        KK.big_banana(s, bx, by, bh, I["ban"], sd, lt=lt, broad=0.27,
                      leaves=[(-1, 12, 0.62), (1, 8, 0.66), (-1, 46, 0.26), (1, 52, 0.24), (-1, 80, 0.06)])
    # houses (single storey, iron roofs: one red, one rusty, the rest galvanised), sized by depth
    walls = I["house"]["walls"]
    roofs = I["house"]["roofs"]
    lamps = []
    chim = None
    for (hx, hy, hw, wi, rf, sd, lit, sdir) in [(400, 786, 34, 0, "grey", 1, True, 1), (478, 790, 38, 1, "red", 2, False, 1),
                                                (560, 772, 30, 2, "rust", 3, True, 1), (744, 784, 34, 3, "grey", 4, True, -1),
                                                (806, 774, 28, 1, "grey", 5, False, -1)]:
        c_, lamp = KK.house_tz(s, hx, hy, hw, walls[wi], roofs[rf], I["house"], sd, lt=lt, night=night, lit=night and lit,
                               side=sdir, storeys=2 if sd == 4 else 1)   # one two-storey town house
        if sd == 3:
            chim = cpt(*c_)
        if lamp:
            lamps.append(lamp)
    CH = dict(I["church"], ground_sh=gsh)
    cwin = KK.church_tz(s, 628, 770, 44, CH, 7, lt=lt, night=night)
    if cwin:
        lamps.append(cwin)
    # one tree in front of the houses
    KK.mango(s, 852, 806, 36, F3, I["trunk"], 14, lt=lt)
    s.add("</g>")
    # figures on the track (kanga colours), sized by depth
    for k, (px, py, ph) in enumerate([(640, 832, 13), (660, 872, 16), (628, 912, 19)]):
        cl, wr = I["person"][k]
        _figure(s, px, py, ph, I["skin"], cl, wr, facing=(1, -1, 1)[k])
    if lamps:
        with galib.mark(s, "town-lights", "lights"):
            for (lx, ly, lw) in lamps:
                gx_, gy_ = cpt(lx, ly)
                galib.glow(s, gx_, gy_, lw * K_C * 1.6, "#ffb85a", 0.22, steps=2)

    # ---------------------------------------------------------------- the dala-dala and the thorn mound it comes from
    mopen(s, "dala-dala", "trains")
    if "dala-dala" in PROBE:
        KN.dala_probe(s, DALA_SPAN[0], DALA_SPAN[1], road_y)
    else:
        KN.dala_dala(s, DALA_X, road_y(DALA_X), mode, night=night)
    mclose(s)
    B3 = I["bush"]
    # a low thorn thicket on a laterite bank: a broad flat mass of a few countable bushes (shade base, mid
    # bodies, lit tops sunward), wider than tall; the minibus comes out from behind it
    tx0 = THICKET_DX
    mound = [(x + tx0, y) for x, y in [(1076, road_y(1076 + tx0) + 7), (1086, 796), (1100, 786), (1122, 781), (1150, 781),
                                        (1172, 786), (1188, 796), (1196, road_y(1196 + tx0) + 7)]]
    s.p(smooth_path(mound), B3[2])
    g_ = random.Random(77)
    bushes = [(x + tx0, y, r) for x, y, r in [(1100, 792, 13), (1128, 783, 16), (1158, 785, 15), (1182, 794, 11)]]
    for (cx, cy, r) in bushes:          # each bush: a shade body, then its sunward mid body
        s.p(KK.lobe(cx, cy + r * 0.12, r * 1.3, r * 0.74, g_), B3[2])
        s.p(KK.lobe(cx + lt * r * 0.18, cy - r * 0.06, r * 1.05, r * 0.6, g_), B3[0])
    for (cx, cy, r) in bushes[1:3]:     # lit crescents on the two taller bushes only
        g2 = random.Random(int(cx))
        s.p(KK.lobe(cx + lt * r * 0.36, cy - r * 0.3, r * 0.7, r * 0.36, g2, n=7), B3[1])
        s.p(KK.lobe(cx + lt * r * 0.12, cy - r * 0.14, r * 0.8, r * 0.4, g2, n=7), B3[0])

    # ---------------------------------------------------------------- foreground corner accents
    # the track over the meadow is drawn with the cluster (one strip from the bottom left to the shelf)
    # a laterite termite mound and a weathered rock at the bottom right, tufts, an aloe at the left
    M3 = I["mound"]
    mx, my = 1452, 968
    s.p(smooth_path([(mx - 44, my + 1), (mx + 10, my - 5), (mx + 74, my + 2), (mx + 10, my + 9)]), gr[2])
    # a lumpy laterite mound: a broad rounded base, one main turret and a lower side turret (smooth outline)
    body = [(mx - 38, my + 1), (mx - 36, my - 10), (mx - 30, my - 20), (mx - 24, my - 24), (mx - 20, my - 34),
            (mx - 12, my - 48), (mx - 4, my - 58), (mx + 3, my - 60), (mx + 8, my - 50), (mx + 11, my - 36),
            (mx + 18, my - 30), (mx + 24, my - 34), (mx + 29, my - 24), (mx + 32, my - 10), (mx + 38, my + 1)]
    s.p(smooth_path(body), M3[0])
    # the shaded flank (away from the light) with the side turret, and a lit flank on the main spire
    s.p(smooth_path([(mx + 3, my - 60), (mx + 8, my - 50), (mx + 11, my - 36), (mx + 18, my - 30), (mx + 24, my - 34),
                     (mx + 29, my - 24), (mx + 32, my - 10), (mx + 38, my + 1), (mx + 4, my + 1), (mx + 5, my - 30)]),
        M3[1] if not night else M3[2])
    s.p(smooth_path([(mx - 24, my - 24), (mx - 20, my - 34), (mx - 12, my - 48), (mx - 4, my - 58), (mx - 7, my - 40),
                     (mx - 14, my - 26)]), M3[2] if not night else M3[1])
    R2 = I["rock"]
    s.p(smooth_path([(1340, 1004), (1384, 996), (1436, 1003), (1388, 1010)]), I["meadow_sh"])
    s.p(smooth_path([(1352, 1002), (1362, 984), (1390, 976), (1412, 986), (1418, 1004)]), R2[1])
    s.p(path([(1356, 998), (1366, 984), (1390, 977), (1396, 990), (1380, 1000)]), R2[0] if not night else R2[1])
    for (nm, tx, ty, th) in TUFTS:
        mopen(s, nm, "plants")
        _tuft(s, tx, ty, th, I["tuft"], int(tx), lt)
        mclose(s)
    KK.aloe(s, 430, 996, 30, I["aloe"], 5, lt=lt)

    # ---------------------------------------------------------------- the framing mass: a Chagga home garden (left)
    FR = I["frame"]
    g_ = random.Random(404)
    s.p(path([(112, H + 20), (122, 700), (136, 640), (148, 640), (156, 700), (162, H + 20)]), FR["trunk"])
    tl = (112, 122, 136) if lt < 0 else (162, 156, 148)
    s.p(path([(tl[0], H + 20), (tl[1], 700), (tl[2], 640), (tl[2] - lt * 4, 640), (tl[1] - lt * 7, 700),
              (tl[0] - lt * 9, H + 20)]), FR["trunk_lit"])
    s.p(path([(140, 690), (60, 600), (52, 606), (128, 712)]), FR["trunk"])
    s.p(path([(156, 680), (250, 590), (258, 598), (168, 700)]), FR["trunk"])
    crown = [(-40, 760, 110), (30, 640, 120), (130, 560, 125), (236, 550, 96), (282, 600, 66), (-20, 520, 110),
             (80, 470, 100), (186, 470, 80)]
    for cx, cy, r in crown:
        s.p(KK.lobe(cx, cy, r * 1.05, r * 0.82, g_), FR["crown"][0])
    for cx, cy, r in crown:
        s.p(KK.lobe(cx + lt * r * 0.1, cy - r * 0.08, r * 0.84, r * 0.64, g_), FR["crown"][1])
    for cx, cy, r in sorted(crown, key=lambda q: q[1])[:4]:
        g2 = random.Random(int(cx * 7 + cy))
        s.p(KK.lobe(cx + lt * r * 0.3, cy - r * 0.34, r * 0.56, r * 0.36, g2, n=7), FR["crown"][2])
        s.p(KK.lobe(cx + lt * r * 0.08, cy - r * 0.18, r * 0.64, r * 0.4, g2, n=7), FR["crown"][1])
    for (nm, bx, by, bh, sd) in BANANAS:
        mopen(s, nm, "plants")
        KK.big_banana(s, bx, by, bh, FR["ban"], sd, lt=lt)
        mclose(s)

    # ---------------------------------------------------------------- smoke, flag, birds (drawn last)
    with galib.mark(s, "cook-smoke", "smoke"):
        MA.smoke_ribbon(s, chim[0], chim[1], 22 * K_C, ANIM.get("cook-smoke", 0.0), I["smoke"][0], I["smoke"][1], wind=1,
                        seed=4, light=lt)
    fpx, fpy = cpt(698.0, 772.0)
    with galib.mark(s, "tz-flag", "flags"):
        KN.tz_flag(s, fpx, fpy, 64 * K_C, 24 * K_C, ANIM.get("tz-flag", 0.0), mode, wind=1)
    if not night:
        galib.birds(s, {"bird": I["bird"]}, [(1226, 152), (1258, 140), (1200, 170)], s=6.5, name="birds")
    return s.text()


def _figure(s, x, y, h, skin, cloth, wrap, facing=1):
    s.p(smooth_path([(x - h * 0.3, y + 0.5), (x, y - h * 0.04), (x + h * 0.35, y + 0.5), (x, y + h * 0.06)]), "#8a4428")
    s.p(path([(x - h * 0.16, y), (x - h * 0.12, y - h * 0.5), (x + h * 0.12, y - h * 0.5), (x + h * 0.16, y)]), wrap)
    s.p(path([(x - h * 0.12, y - h * 0.46), (x - h * 0.1, y - h * 0.78), (x + h * 0.1, y - h * 0.78), (x + h * 0.12, y - h * 0.46)]),
        cloth)
    # an arm swinging on the walking side (skin), so the figure is not a column
    s.p(path([(x + facing * h * 0.09, y - h * 0.76), (x + facing * h * 0.16, y - h * 0.5), (x + facing * h * 0.11, y - h * 0.48),
              (x + facing * h * 0.05, y - h * 0.72)]), skin)
    s.circle(x, y - h * 0.87, h * 0.1, skin)
    s.p(path([(x - h * 0.14, y - h * 0.95), (x + h * 0.14, y - h * 0.95), (x + h * 0.1, y - h * 1.06), (x - h * 0.1, y - h * 1.06)]),
        wrap)


def _tuft(s, x, y, h, T2, seed, lt):
    g = random.Random(seed)
    n = 9
    for k in range(n):
        u = -1 + 2 * (k + g.uniform(0.2, 0.8)) / n
        ln = h * g.uniform(0.6, 1.0) * (1 - 0.3 * abs(u))
        tx, ty = x + u * h * 0.6, y - ln
        bw = max(1.2, h * 0.05)
        bx = x + u * h * 0.14
        col = T2[0] if u * lt <= 0.2 else T2[1]
        s.p(f"M{bx - bw:.1f},{y:.1f} Q{bx + (tx - bx) * 0.2:.1f},{ty + ln * 0.2:.1f} {tx:.1f},{ty:.1f} "
            f"Q{bx + (tx - bx) * 0.3 + bw:.1f},{ty + ln * 0.35:.1f} {bx + bw:.1f},{y:.1f} Z", col)


if __name__ == "__main__":
    t = render_all(build, "kilimanjaro", "noon", frame=FRAME)
    print("mean s", sum(t) / len(t))
