"""Mount Kinabalu from Kundasang, as a shin-hanga print (after Hiroshi Yoshida's mountain series).

Run: nice uv run -q --with numpy --with pillow python prototypes/render/woodblock/kinabalu.py
Writes kinabalu-h12.00-app.png (noon), kinabalu-h21.00-app.png (moonlit night) and wallpaper/kinabalu.png
(sunrise: the granite turns orange-gold, ref-1) into the night folder (WB_OUT overrides the folder).

From references/kinabalu/notes.md and ref-1/ref-2: a long granite summit plateau whose skyline is crenellated
with spires end to end (no snow), smooth pale slabs dropping to a dark blue-green montane forest belt, a darker
cloud-forest fringe at the rock's foot; in front, the farm hills of Kundasang with small tin-roofed houses.
Layer 2 of the data is the massif (plateau y ~270-300 between x 760 and 1240), layer 3 the near hills
(lowered toward the valley floor so the massif keeps the frame, a poster liberty).
"""
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import woodblock as wb  # noqa: E402

D = wb.load_peak("kinabalu")
L1, L2, L3 = (np.array(D["layers"][i]["ridge"], dtype=float) for i in (1, 2, 3))
XS = np.arange(401) * 4.0
HZ = 630.0
L3 = 690 - (690 - L3) * 0.55


def crenellate(r):
    """Spires along the plateau: teeth of uneven width and height (taller slender ones right of Low's Peak:
    St John's and South Peak), blunt knob at Low's Peak (x 860)."""
    rng = np.random.default_rng(404)
    out = r.copy()
    x = 700.0
    # c8 (lead review c7: the spires read as icicles hanging DOWN): towers now rise UP out of the plateau as
    # steep-sided blocks (ref-1: squared granite towers with a few sharp tips), so the crown is the jagged edge
    while x < 1560:
        w = rng.uniform(14, 34)
        env = min(1.0, (x - 700) / 120, (1560 - x) / 200)
        h = rng.uniform(10, 26) * env
        if 940 < x < 1120 and rng.random() < 0.5:
            h *= 1.7  # the slender southern spires
        if 830 < x < 890:
            h = 34.0 * env  # Low's Peak: the highest, a broad blunt tower
            w = max(w, 30.0)
        d = np.abs(XS - (x + w / 2)) / (w / 2)
        tip = rng.random() < 0.35  # a few sharp tips; most towers squared with a slanting top
        s = np.clip((XS - x) / w, 0, 1)
        if rng.random() < 0.5:
            s = 1 - s
        prof = np.clip(1 - d, 0, 1) ** 0.6 if tip else np.clip((1 - d) * 2.6, 0, 1) * (0.55 + 0.45 * s)
        out = np.minimum(out, r - h * prof)
        x += w + rng.uniform(6, 26)
    return out


L2RAW = L2.copy()  # c8: the rock foot follows the plateau, not every tower of the crown
L2 = crenellate(L2)

PAL = {
    "noon": dict(sky0="#1f56a8", sky1="#d8e6ee", far="#9fb3c6", far2="#87a0b4", rock="#c4c2ba", rock2="#8e8c88",
                 rocksh="#6f7480", slab="#dcdad2", streak="#6a6c70", fringe="#1c302e", forest="#2c4c48",
                 forest2="#1f3a38", forestlt="#3e5e52", hill="#8c9452", hill2="#5c6438", plot="#8fae5a",
                 soil="#9a7a58", shelter="#e8eae6", lawn="#b4a466", lawn2="#8a7a48", key="#3a4450",
                 roofs=["#b8402e", "#3a7a5a", "#3a5f9a", "#c86a2e"], wall="#ece6d8", wallsh="#c4bcae",
                 pine="#1c3424", cloud="#ffffff", cloudsh="#d9e2ec", cloudsh2="#a9b8cc", win="#2a3440"),
    "night": dict(sky0="#060a24", sky1="#26366c", far="#26345e", far2="#1e2a52", rock="#9aa6c8", rock2="#5e6a94",
                  rocksh="#3c4672", slab="#b4bedc", streak="#3a4470", fringe="#080e1e", forest="#101a32",
                  forest2="#0a1226", forestlt="#18243e", hill="#18223a", hill2="#101830", plot="#1e2a44",
                  soil="#1a2034", shelter="#4a5680", lawn="#30445e", lawn2="#162034", key="#1a2250",
                  roofs=["#3a2a40", "#1e3040", "#20305a", "#3a2c3a"], wall="#4a5274", wallsh="#343c5c",
                  pine="#060a16", cloud="#5a6aa0", cloudsh="#3e4c84", cloudsh2="#2c3868", win="#ffcf7a"),
    "dawn": dict(sky0="#2c3a7c", sky1="#f6c49a", far="#b49ab4", far2="#9a84a4", rock="#f2b07a", rock2="#c07a62",
                 rocksh="#7a5a72", slab="#ffd0a0", streak="#8a5a5a", fringe="#1a2228", forest="#2a3a44",
                 forest2="#1e2c36", forestlt="#3c4a50", hill="#5a6448", hill2="#3e4a3a", plot="#7a8a52",
                 soil="#8a6a52", shelter="#f0d8c8", lawn="#9a8a5a", lawn2="#6a5e44", key="#4a3a58",
                 roofs=["#b8402e", "#3a6a5a", "#3a5088", "#c86a2e"], wall="#f2d8c4", wallsh="#c0a49a",
                 pine="#18242a", cloud="#ffe2cc", cloudsh="#e8b4b4", cloudsh2="#b48aa4", win="#ffd890"),
}


def pts(r, x0=-20, x1=1620):
    return [(x, float(np.interp(x, XS, r))) for x in np.arange(x0, x1 + 0.1, 4.0)]


def rock_foot(x):
    """The lower edge of bare granite: deep under the plateau (slabs), tapering out at both shoulders, with
    pointed tongues of rock running down gullies into the forest (a zigzag, not round lobes)."""
    y = float(np.interp(x, XS, L2RAW))
    env = max(0.0, min(1.0, (x - 560) / 220, (1600 - x) / 260))
    return y + float(np.interp(x, FOOT_X, FOOT_D)) * env


_fr = np.random.default_rng(77)
FOOT_X, FOOT_D = [], []
_x = -40.0
while _x < 1660:
    base = 70 + 60 * math.sin((_x - 600) / 1000 * math.pi)
    # c8 (lead review c7: pointed rock tongues read as icicles hanging from the plateau): the granite now
    # ends in broad rounded bays, and forested spurs rise UP into it as wide blunt wedges (ref-1)
    FOOT_X.append(_x)
    FOOT_D.append(base + _fr.uniform(4, 14))
    w = _fr.uniform(50, 110)
    if _fr.random() < 0.55:  # a forested spur climbing into the rock
        FOOT_X.append(_x + w * 0.5)
        FOOT_D.append(base - _fr.uniform(22, 48))
    _x += w
FOOT_X, FOOT_D = np.array(FOOT_X), np.array(FOOT_D)


def draw(v, mode):
    p = PAL[mode]
    fw = v.W / v.s
    full = np.ones((v.H, v.W), dtype=np.float32)
    # --- sky ---------------------------------------------------------------------------------------
    v.bokashi(full, p["sky0"], v.fy0, p["sky1"], HZ, gamma=0.8)
    if mode == "night":
        mx, my = v.fx0 + fw * 0.17, max(130.0, v.fy0 + 100)
        v.radial(full, "#4a5c9a", mx, my, 20, 210, alpha=0.5)
        sr = np.random.default_rng(5)
        stars = [(sr.uniform(v.fx0, v.fx0 + fw), sr.uniform(v.fy0, 420)) for _ in range(170)]
        stars = [s for s in stars if math.hypot(s[0] - mx, s[1] - my) > 80 and s[1] < np.interp(s[0], XS, L2) - 16]
        v.dots(stars[:110], "#e9ecf8", 0.8, alpha=0.8)
        v.dots(stars[110:], "#f2f2fa", 1.3, alpha=0.95)
        v.fill(v.ellipse_mask([(mx, my, 22, 22)]), "#f6efcf")
    if mode == "dawn":
        v.radial(full, "#ffd2a8", v.fx0 + fw * 0.95, HZ - 40, 40, 640, alpha=0.45)
    if mode != "night":
        pass  # c14 (lead review c13): open-sky flat cloud loaf removed, it read as a sticker
    # --- far ranges (layer 1) ----------------------------------------------------------------------
    v.bokashi(v.mask([pts(L1) + [(1620, 900), (-20, 900)]]), p["far"], 580, p["far2"], 690)
    # --- the massif: forest everywhere, granite above the rock foot ----------------------------------
    m2 = v.mask([pts(L2) + [(1620, 900), (-20, 900)]])
    v.bokashi(m2, p["forest"], 380, p["forest2"], 700)
    xs = np.arange(-20, 1620.1, 4.0)
    foot = [(x, rock_foot(x)) for x in xs]
    mr = v.mask([pts(L2) + foot[::-1]]) * m2
    v.bokashi(mr, p["rock"], 270, p["rock2"], 470, gamma=1.1)
    # shade faces: the right side of each big buttress (light from the left), ragged vertical planes
    zr = np.random.default_rng(21)
    shades = []
    for bx in (760.0, 905.0, 1010.0, 1150.0, 1290.0, 1420.0):
        top = float(np.interp(bx, XS, L2))
        bot = rock_foot(bx + 30)
        w = zr.uniform(34, 70)
        left = [(bx + zr.uniform(-4, 4) + 6 * math.sin(k), top + (bot - top) * k / 8) for k in range(9)]
        right = [(bx + w * (0.6 + 0.4 * k / 8) + zr.uniform(-5, 5), top + 6 + (bot - top) * k / 8) for k in range(9)]
        shades.append(left + right[::-1])
    v.fill(v.mask(shades) * mr, p["rocksh"], alpha=0.5)
    # the pale south-west slab at the plateau's left end (catches the light)
    slab = [(700, float(np.interp(700, XS, L2)) + 18), (770, float(np.interp(770, XS, L2)) + 10), (812, 400), (770, 440),
            (716, 430)]
    # c15 (lead review c14: the pale triangle looked pasted): a soft wipe into the rock, not a hard light block
    v.bokashi(v.mask([slab]) * mr, p["slab"], 380, p["rock"], 440, alpha=0.35)
    # water streaks: a few long tapered dark bands down the granite (not hairlines)
    sr2 = np.random.default_rng(31)
    streaks = []
    x = 820.0
    while x < 1500:
        top = float(np.interp(x, XS, L2)) + sr2.uniform(10, 30)
        bot = rock_foot(x) + 12  # c8: stains run down to the forest (cut by the rock mask), never end mid-face
        if bot - top > 40:
            w = sr2.uniform(8, 14)
            # c8: narrow at the top, widening down (a stain spreading down the slab, never an icicle)
            streaks.append([(x + w * 0.35, top), (x + w * 0.6, top + 2), (x + w, bot), (x, bot - 3)])
        x += sr2.uniform(50, 110)
    v.fill(v.mask(streaks) * mr, p["streak"], alpha=0.32)
    # the cloud-forest fringe: a darker scalloped band hugging the rock's foot
    fr = np.random.default_rng(41)
    fringe_top = [(x, y - 2) for x, y in foot]
    fringe_bot = [(x, y + 9 + 3 * math.sin(x / 7.0) + fr.uniform(-1, 1)) for x, y in foot]
    below = v.mask([foot + [(1620, 900), (-20, 900)]])
    v.fill(v.mask([fringe_top + fringe_bot[::-1]]) * m2 * below, p["fringe"], alpha=0.85)
    # the lower montane forest: a second, lighter band whose upper edge is a crown scallop
    cr = np.random.default_rng(43)
    ells = []
    x = -60.0
    while x < 1680:
        r = cr.uniform(4, 10)
        yb = max(float(np.interp(x, XS, L2)) + 40, 470 + 0.07 * (x - 400) + 10 * math.sin(x / 160.0) + cr.uniform(-2, 2))
        ells.append((x, yb, r, r * 0.7))
        x += r * cr.uniform(0.9, 1.6)
    band = v.ellipse_mask(ells)
    under = v.mask([[(x_, y_ + 0.0) for x_, y_, *_ in ells] + [(1700, 900), (-80, 900)]])
    below2 = v.mask([[(x_, y_ + 12) for x_, y_ in foot] + [(1620, 900), (-20, 900)]])
    for mm in (band, under):
        v.bokashi(mm * m2 * below2, p["forestlt"], 500, p["forest"], 640)
    # c9 (own thumbnail review: the montane forest was one flat plain band): a few forested spurs run down
    # from the crown's foot, each a shaded flank in the darker forest ink with a stepped edge, their feet
    # hidden behind the farm hills (uneven spacing and width)
    spr = np.random.default_rng(45)
    flanks = []
    for x0, wd, ln in ((330.0, 70, 260), (610.0, 110, 240), (760.0, 60, 220), (1130.0, 120, 260), (1390.0, 80, 230)):
        y0 = max(float(np.interp(x0, XS, L2)) + 40, 470 + 0.07 * (x0 - 400) + 10 * math.sin(x0 / 160.0))
        left, right = [], []
        for k in range(7):
            t = k / 6
            yy = y0 + ln * t
            left.append((x0 + 40 * t + spr.uniform(-4, 4), yy))
            right.append((x0 + 40 * t + wd * t ** 0.8 + spr.uniform(-6, 6), yy))
        flanks.append(left + right[::-1])
    v.fill(v.mask(flanks) * m2 * below2, p["forest2"], alpha=0.55)
    v.keyline(pts(L2), p["key"], 1.0, seed=1)
    # --- Kundasang's farm hills (layer 3) -----------------------------------------------------------
    m3 = v.mask([pts(L3) + [(1620, 900), (-20, 900)]])
    v.bokashi(m3, p["hill"], 560, p["hill2"], 720)
    if mode == "night":
        # c12: the farm hills' crest catches the moon (upper-left): a lighter graded rim along the skyline
        rim = [(x, y + 24 + 12 * math.sin(x / 90.0) + 8 * math.sin(x / 37.0 + 1.3)) for x, y in pts(L3)]
        v.bokashi(v.mask([pts(L3) + rim[::-1]]) * m3, "#2e3e64", 560, p["hill"], 640, alpha=0.75)
    # contour plots: a few terraced patches (bright rows, brown soil) and white rain shelters on the flanks
    pr = np.random.default_rng(51)
    plots, soils, shel = [], [], []
    for k in range(11):
        cx = pr.uniform(v.fx0 + 60, v.fx0 + fw - 60)
        top = float(np.interp(cx, XS, L3))
        cy = top + pr.uniform(16, 50)
        w = pr.uniform(60, 130)
        h = pr.uniform(12, 22)
        sl = pr.uniform(-0.12, 0.12)
        poly = [(cx - w / 2, cy - w / 2 * sl), (cx + w / 2, cy + w / 2 * sl), (cx + w / 2 - 6, cy + w / 2 * sl + h),
                (cx - w / 2 + 6, cy - w / 2 * sl + h)]
        (plots if k % 3 else soils).append(poly)
        if k % 4 == 1:
            shel.append([(cx - 14, cy + 3), (cx + 18, cy + 3 + 32 * sl), (cx + 18, cy + 9 + 32 * sl), (cx - 14, cy + 9)])
    v.fill(v.mask(plots) * m3, p["plot"], alpha=0.0)  # c7: pasted-looking patches: left out (calm hills)
    v.fill(v.mask(soils) * m3, p["soil"], alpha=0.0)
    v.fill(v.mask(shel) * m3, p["shelter"], alpha=0.0)
    v.keyline(pts(L3), p["key"], 1.0, seed=2, alpha=0.7)
    # tin-roofed houses: a cluster (the town) on the hill shoulder below the plateau, ~8 m each, one scale
    hr = np.random.default_rng(61)
    lit = []
    # c15 (lead review c14: tiny white cubes): fewer, wider, lower houses in muted walls under broad overhanging
    # hipped roofs (the roof is the big shape, as tin roofs read from afar), set back to front so nearer ones overlap
    hs = []
    for k in range(16):
        hx = 900 + hr.normal(0, 110)
        hs.append((float(np.interp(hx, XS, L3)) + hr.uniform(16, 44), hx, hr.uniform(14, 20), hr.uniform(4.5, 6.5), k))
    hs.sort()
    wall = {"noon": "#c2b89e", "night": p["wall"], "dawn": "#c8a898"}[mode]
    wallsh = {"noon": "#968d78", "night": p["wallsh"], "dawn": "#9a7e7c"}[mode]
    for base, hx, w, h, k in hs:
        v.fill(v.mask([[(hx, base), (hx + w, base), (hx + w, base - h), (hx, base - h)]]), wall)
        v.fill(v.mask([[(hx + w * 0.62, base), (hx + w, base), (hx + w, base - h), (hx + w * 0.62, base - h)]]), wallsh)
        roof = p["roofs"][k % 4]
        v.fill(v.mask([[(hx - 2.5, base - h + 0.5), (hx + w + 2.5, base - h + 0.5), (hx + w * 0.78, base - h - 5),
                        (hx + w * 0.22, base - h - 5)]]), roof)
        v.fill(v.mask([[(hx + w * 0.5, base - h + 0.5), (hx + w + 2.5, base - h + 0.5), (hx + w * 0.78, base - h - 5),
                        (hx + w * 0.5, base - h - 5)]]), "#000000", alpha=0.18)
        lit.append((hx + w * 0.3, base - h * 0.5))
        if mode == "night" and k % 3 != 2:
            # c12: a lit window pane (a small warm rectangle, not a 1 px dot) on two houses in three
            wx, ww = hx + w * 0.12, w * 0.34
            v.fill(v.mask([[(wx, base - h * 0.25), (wx + ww, base - h * 0.25), (wx + ww, base - h * 0.75),
                            (wx, base - h * 0.75)]]), p["win"], alpha=0.95)
    # --- the near lawn and a Norfolk pine (Perkasa hill), all inside the frame ---------------------
    lr = np.random.default_rng(71)
    lawn = [(x, 770 - 26 * ((x - v.fx0) / fw) + 5 * math.sin(x / 80.0) + lr.uniform(-1, 1))
            for x in np.arange(v.fx0 - 30, v.fx0 + fw + 31, 10.0)]
    ml = v.mask([lawn + [(v.fx0 + fw + 30, 905), (v.fx0 - 30, 905)]])
    v.bokashi(ml, p["lawn"], 750, p["lawn2"], 880)
    v.keyline(lawn, p["key"], 1.0, seed=72, alpha=0.6)
    # the winding road up from the resort lawn toward the town (ref-2), tapering with distance
    road_c = {"noon": "#d6ccb0", "night": "#56668e", "dawn": "#e6c2a6"}[mode]
    ctr = []
    for t in np.linspace(0, 1, 40):
        x = v.fx0 + fw * (0.66 - 0.2 * t) + 60 * math.sin(t * 5.0) * (1 - t)
        ylawn = float(np.interp(x, [q[0] for q in lawn], [q[1] for q in lawn]))
        y = 905 - (905 - ylawn) * t
        ctr.append((x, y, 70 * (1 - t) ** 1.5 + 4))
    road = [(x - w / 2, y) for x, y, w in ctr] + [(x + w / 2, y) for x, y, w in ctr[::-1]]
    v.fill(v.mask([road]) * ml, road_c, alpha=0.9)
    # Araucaria: a straight trunk with flat tiers of branches (one silhouette)
    tx = v.fx0 + fw * 0.86
    ty = float(np.interp(tx, [q[0] for q in lawn], [q[1] for q in lawn])) + 6
    H = 230.0
    tiers = []
    for k in range(11):
        t = k / 10
        y = ty - H * (0.18 + 0.8 * t)
        w = (1 - t) * 38 + 6 + lr.uniform(-4, 4)
        tiers.append([(tx - w, y + 3), (tx - w * 0.3, y - 5), (tx + w * 0.3, y - 5), (tx + w, y + 3), (tx, y + 8)])
    # c9 (lead review c8: the 230 px pine was out of scale with the ~8 px village houses): left out
    v.fill(v.mask(tiers + [[(tx - 3, ty), (tx + 3, ty), (tx + 1, ty - H), (tx - 1, ty - H)]]), p["pine"], alpha=0.0)
    if mode == "night":
        v.dots(lit, p["win"], 1.3, alpha=0.95)
        for hx, hy in lit[::4]:
            v.radial(v.ellipse_mask([(hx, hy, 12, 12)]), "#ffd27a", hx, hy, 1, 12, alpha=0.3)
    v.paper(0.010 if mode != "night" else 0.007)


def main():
    out = os.environ.get("WB_OUT", wb.NIGHT)
    t0 = time.time()
    fw = 1140.0  # c9: tighter on the crown (was 1240): less plain forest/lawn below, a bigger focal massif
    for mode, name in [("noon", "kinabalu-h12.00-app.png"), ("night", "kinabalu-h21.00-app.png")]:
        v = wb.View(1280, 820, 1050 - 0.5 * fw, 845 - fw * 820 / 1280, fw, ss=3, seed=7)
        draw(v, mode)
        print(v.save(os.path.join(out, name)), round(time.time() - t0, 1))
    v = wb.wall_view(1000 - 0.5 * 1240, 860 - 1240 / 1.6, 1240, ss=2)
    draw(v, "dawn")
    print(v.save(os.path.join(out, "wallpaper", "kinabalu.png")), round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
