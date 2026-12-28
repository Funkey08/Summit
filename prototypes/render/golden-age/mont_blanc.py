"""Mont Blanc from the Refuge du Lac Blanc (July): the golden-age REFERENCE mountain, rebuilt on galib to STYLE.md.

Run: export GA_OUT=<night>/renders/golden-age; nice uv run --with numpy --with pillow --with skia-python python mont_blanc.py
References: references/mont-blanc/notes.md + ref-1 (the Aiguilles de Chamonix as a row of granite needles nearly as
high as the dome, snow in their gullies; Tacul and Maudit rising to Mont Blanc's broad dome; the Bossons glacier
pouring toward the valley; a dark spruce wall; the grey-green gneiss slope of the Aiguilles Rouges in front with snow
patches), ref-2 (Lac Blanc), _culture/notes.md (wooden refuge, ibex, alpenrose, the Aiguille du Midi station, the
Montenvers rack train, Savoyard church spire, the French tricolour).
Geometry (skyline right of the summit hand-traced from ref-1, near slope, frame 1.27x about y 800) is shared with
mont_blanc_eve.py (the eve version, kept for comparison). What the rebuild changes (STYLE.md 15): the Aiguilles are
five needles of different width and shoulder kept under the title box; the dome is shaded spur by spur (one summit
face + the Goûter's face, zigzag edges) instead of ruled stripes; Chamonix is grown on three tiers with spruces
behind; Lac Blanc mirrors the slope with a broken waterline and glints; every moving thing is marked.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import galib as g  # noqa: E402
import mont_blanc_eve as eve  # noqa: E402  (geometry only)

PEAK = "mont-blanc"
FRAME = (1.27, 800)
FOOT, SX, LW = eve.FOOT, eve.SX, eve.LW
RAW = list(eve.RAW_SMOOTH)        # data ridge + the hand-traced right profile, no needles


def app_to_design(ax, ay):
    k, py = FRAME
    return ax / 0.8 / k, (ay / 0.8 - py) / k + py


TITLE_X, TITLE_Y = app_to_design(512, 287)   # the title box's corner in design units (~504, 456)

# the Aiguilles de Chamonix: (centre design x, half width, tip height above the plinth, lean); to the left Charmoz,
# Grépon, Blaitière, Plan, lower and of different widths; the Aiguille du Midi (station) the tallest, just right of
# the title box. The left skyline is pressed onto a plinth level so no rock enters the title box (STYLE.md 3).
NEEDLES = [(36, 16, 16, -0.2), (98, 24, 50, 0.3), (150, 10, 22, 0.0), (206, 14, 12, -0.1), (262, 28, 42, 0.25),
           (318, 12, 20, -0.3), (378, 18, 26, -0.2), (436, 24, 34, 0.15), (520, 20, 96, -0.1)]
# G-s1 c5 (open fault: the needles read as an even comb): the title-box clamp put every tall tip on ONE line; each
# needle now stops a different depth under the box floor (design units), so the row rises and falls in groups
CLAMP_DROP = [30, 0, 22, 44, 6, 36, 14, 0, 0]


def plinth_ridge(x):
    """The common plinth under the needles: a gently rising line from the left edge to the Midi col, joining the
    data ridge (Tacul) right of x ~640 by a smooth ramp (the data's own spikes there read as fangs)."""
    def base(x_):
        return 532 - 0.07 * x_ + 8 * math.sin(x_ / 61.0)
    if x > 560:
        t = min(1.0, (x - 560) / 80.0)
        t = t * t * (3 - 2 * t)
        return base(560) * (1 - t) + ridge_y(640) * t if x < 640 else ridge_y(x)
    return base(x)


def ridge_y(x):
    """The data ridge at design x, linearly interpolated between samples (a rounded index makes a staircase whose
    samples differ between polylines started at different x, and the rock rim peeks through as dots)."""
    u = min(400.0, max(0.0, x / 4))
    i = min(399, int(u))
    t = u - i
    return eve.my(RAW[i] * (1 - t) + RAW[i + 1] * t)


def needle_top(x):
    """Skyline with needles: straight-sided spires with an asymmetric shoulder (long rise, short drop), tips never
    inside the title box."""
    y = plinth_ridge(x)
    for (cx, hw, h, lean), drop in zip(NEEDLES, CLAMP_DROP):
        u = (x - cx) / hw
        if -1 < u < 1:
            v = u - lean
            prof = max(0.0, 1 - abs(v) / (1 + lean if v < 0 else 1 - lean)) if abs(v) < 1.6 else 0.0
            tip = plinth_ridge(cx) - h
            if cx < TITLE_X:
                tip = max(tip, TITLE_Y + 8 + drop)
            y = min(y, plinth_ridge(x) - (plinth_ridge(x) - tip) * prof)
    return y


def top(x):
    return needle_top(x) if x < 640 else ridge_y(x)


# ---- palettes (base ramps + the photos' colours)
OVER = {
    "noon": dict(granite=["#d6ae8e", "#b48e74", "#806272", "#5e4a5a"], rock=["#7a7c92", "#5a5c74", "#45465e", "#30304a"],
                 conifer=["#4a7050", "#2f5240", "#223f34", "#18302a"], stone=["#aab0a0", "#8a9284", "#6a7266", "#525a52"],
                 meadow=["#9cb060", "#7d9450", "#62783e", "#4c5e34"], water=["#8ccac4", "#6cbab4", "#3d8f94", "#2a6c76"],
                 wood=["#9a6a44", "#7a4e32", "#5a3a28", "#3c2820"]),
    "night": dict(granite=["#504c7c", "#3c3a6c", "#2a2a58", "#1e1e48"], stone=["#3e4474", "#30366a", "#242a58", "#1a1e48"],
                  water=["#2a3a78", "#1e2c62", "#142050", "#0c143a"]),
    "dawn": dict(granite=["#e0a088", "#b8806e", "#70506a", "#4e3a56"], water=["#c0a0c0", "#9c90c0", "#6a6aa0", "#4a4a80"],
                 stone=["#a08a90", "#806e7c", "#5e5266", "#443e56"]),
}
FLAG_FR = ["#2a4aa8", "#ffffff", "#d22a2a"]
g.species("mb-spruce", g.conifer, "conifer", w=0.27)
g.species("mb-larch", g.conifer, "meadow", w=0.3)


def build(mode, W, H):
    P = g.palette(mode, **OVER.get(mode, {}))
    s = g.Svg(W, H)
    lt = -1
    g.sky(s, P, horizon=700)
    if P.night:
        mx, my_ = app_to_design(610, 84)
        g.night_sky(s, P, seed=21, n=240, ymax=560, moon_xy=(mx, my_), moon_kw=dict(r=27, phase=1.0),
                    avoid=lambda x, y: math.hypot(x - mx, y - my_) < 80)
    else:
        # G-s1 c5: fine-weather alto-stratus streaks right of the summit instead of the set's stamped cumulus lens
        g.cloud(s, P, 1060, 330, 380, 30, seed=8, name="cloud-gouter", light=lt, kind="streaks")

    # ---- the massif body (rock), the Aiguilles in warm granite on their plinth
    sky_line = [(x, top(x)) for x in range(-10, 1621, 4)]
    s.p(g.path(sky_line + [(1620, 900), (-10, 900)]), P.ink("rock", 1))

    def plinth(x):
        base = 600 + 12 * math.sin(x / 53.0) + 7 * math.sin(x / 17.0 + 1.0)
        if x > 500:
            base = max(plinth_ridge(x) + 4, min(base, plinth_ridge(x) + 90 - (x - 500) * 0.66))
        return base
    GX1 = 620
    gr = [(x, top(x)) for x in range(-10, GX1, 4)] + [(x, plinth(x)) for x in range(GX1, -14, -8)]
    s.p(g.path(gr), P.ink("granite", 1))
    cid = s.clip(g.path(gr))
    s.add(f'<g clip-path="url(#{cid})">')
    for ni, (cx, hw, h, lean) in enumerate(NEEDLES):   # shaded right flank, closing to a short gully under the tip
        # c5: one stripe per needle in the deep ink read as an even comb; only the tallest needle of each group
        # (Charmoz-Grépon, Blaitière, Plan, Midi) keeps its shaded flank (a half-step shade for the others pushed
        # noon inks to 27 > 26, so they stay lit granite)
        if ni not in (1, 4, 7, 8):
            continue
        ink = 3
        tx = cx + lean * hw
        ty = top(tx)
        rx = cx + hw
        pf = plinth(rx)
        # the flank shade: full width under the tip, narrowing to a gully that runs on to the plinth's foot (a flat
        # end mid-face reads as a pennant, a full-width band to the foot as a ruled stripe)
        s.p(g.path([(tx, ty - 2), (rx + 4, top(rx + 4)), (rx + 3, ty + (pf - ty) * 0.5), (tx + hw * 0.45, pf + 4),
                    (tx + hw * 0.15, pf + 4), (tx + 1, ty + (pf - ty) * 0.4)]), P.ink("granite", ink))
    # snow sits in the cols between the needles (ref-1): hung from the skyline at each col, deepest at the col and
    # tapering up both flanks, so it is cut by the silhouette and never floats as a lens
    sg = random.Random(5)
    for ci, ((ax, _, _, _), (bx, _, _, _)) in enumerate(zip(NEEDLES, NEEDLES[1:])):
        if ci in (1, 4, 6):   # some cols stay bare (ref-1: snow lies unevenly), so the row is no even crown
            continue
        colx = (ax + bx) / 2 + sg.uniform(-6, 6)
        ww = min(sg.uniform(26, 38), (bx - ax) / 2)
        dmax = sg.uniform(12, 20)
        up = [(x, top(x) - 1) for x in range(int(colx - ww), int(colx + ww) + 1, 3)]
        lo = [(x, top(x) + dmax * max(0.0, 1 - abs(x - colx) / ww) ** 0.8) for x in range(int(colx + ww), int(colx - ww) - 1, -3)]
        s.p(g.path(up + lo), P.ink("snow", 1))
    s.add("</g>")

    # ---- the snow mantle: Tacul, Maudit, Mont Blanc, the Dôme du Goûter (the Goûter rock right of ~1100 bare)
    def depth(x):
        dome = 250 * math.exp(-((x - (SX + 80)) / 300.0) ** 2) + 90 * math.exp(-((x - 1180) / 170.0) ** 2)
        d = 1 + (dome + 24) / (1 + math.exp(-(x - 596) / 18.0))
        d *= min(1.0, max(0.05, (x - 596) / 50.0))   # Tacul's left flank above the Midi col: a shallow mantle, never down to the forest
        return d / (1 + math.exp((x - 1075) / 16.0)) + 1
    cap = g.snow_cap(s, top, 596, 1146, depth, P.ink("snow", 0), seed=4, tongue=(6, 16), width=(50, 100), gap=(40, 70))
    cid = s.clip(g.path(cap))
    s.add(f'<g clip-path="url(#{cid})">')
    # spur by spur, light from the left: the summit's right face runs from the skyline (summit -> Bosses col) down
    # to the forest with a stepped left edge; the Dôme du Goûter's right face likewise; Tacul and the summit's
    # left slope keep the lit, purest white (STYLE.md 5)
    sy = top(SX)
    zz = random.Random(31)

    def face(xa, xb, foot_l, foot_r, steps=6, zig=7, zig_r=0):
        crest = [(x, top(x) - 2) for x in range(int(xa), int(xb) + 1, 8)]
        ya, yb = top(xa), top(xb)
        right = []
        if zig_r:  # c5: a stepped right edge too, so a long facet never reads as a ruled beam
            for k in range(1, steps):
                t = k / steps
                right.append((xb + (foot_r - xb) * t + zz.uniform(-zig_r, zig_r) * t * (1 - t) * 2, yb + (780 - yb) * t))
        edge = []
        for k in range(steps, -1, -1):  # the left edge, from the forest back up to the crest start
            t = k / steps
            edge.append((xa + (foot_l - xa) * t + zz.uniform(-zig, zig) * t * (1 - t) * 2, ya + (780 - ya) * t))
        return crest + right + [(foot_r, 780)] + edge
    # G-s1 c5 (open fault: the summit face read as one sheer wall): two spur facets hung from the crest, each
    # running diagonally down-right from its own crest segment, with a lit spur rib between them (anchored at the
    # skyline, never hanging mid-face); the outer facet one step lighter. (Three near-vertical faces read as a
    # striped curtain: tried and reverted.)
    facets = []
    for xa, xb, fl, fr, ink, st in ((SX + 4, SX + 96, SX + 150, SX + 330, 2, 6), (SX + 128, SX + 200, SX + 400, SX + 470, 1, 5)):
        facets.append((face(xa, xb, fl, fr, st, zig=22, zig_r=26), ink))
        s.p(g.path(facets[-1][0]), P.ink("snow", ink))
    s.p(g.path(face(1012, 1100, 1040, 1160, 4)), P.ink("snow", 2))
    s.add("</g>")

    # the Bossons glacier: one broad tongue in the snow's tones, a blunt serac front above the forest line
    gx = SX + 290
    gt = top(gx) + 24 + 250 * math.exp(-((gx - (SX + 80)) / 300.0) ** 2) - 70
    tongue = [(gx - 70, gt), (gx + 30, gt + 6), (gx + 54, gt + 40), (gx + 60, 560), (gx + 66, 620), (gx + 62, 700),
              (gx - 50, 700), (gx - 58, 640), (gx - 70, 580), (gx - 76, 520)]
    s.p(g.path(tongue), P.ink("snow", 0))
    tc = s.clip(g.path(tongue))
    s.add(f'<g clip-path="url(#{tc})">')
    s.p(g.path([(gx + 22, gt + 40), (gx + 90, gt), (gx + 90, 720), (gx + 34, 720)]), P.ink("snow", 1))
    # c5: the spur facets run on over the glacier (the tongue's flat top cut them off as panels)
    for poly, ink in facets:
        s.p(g.path(poly), P.ink("snow", ink))
    sr = random.Random(15)
    xs = gx - 76.0
    while xs < gx + 70:
        bw = sr.uniform(18, 44)
        ty = 640 + sr.uniform(-12, 12) + 0.16 * (xs - gx)   # a stepped ice fall, not a row of equal blocks
        s.p(g.path([(xs, ty + 3), (xs + 4, ty), (xs + bw - 3, ty), (xs + bw, ty + 3), (xs + bw, 720), (xs, 720)]),
            P.ink("ice", 0))
        s.p(g.path([(xs, ty + 10), (xs + bw, ty + 11), (xs + bw, 720), (xs, 720)]), P.ink("ice", 2))
        xs += bw
    s.add("</g>")

    # the Aiguille du Midi station on the tallest needle (a light at night)
    mxx = NEEDLES[-1][0] + NEEDLES[-1][3] * NEEDLES[-1][1]
    myy = top(mxx)
    s.rect(mxx - 6, myy - 8, 12, 10, P.ink("rock", 3))
    s.rect(mxx - 1.6, myy - 22, 3.2, 14, P.ink("rock", 3))
    if P.night:
        with g.mark(s, "midi-light", "lights"):
            g.lamp(s, P, mxx, myy - 4, r=2.6)

    # ---- the forest wall (spruce with larch stands at its top), lit tips, gullies
    def fbase(x):
        return 690 + 30 * math.sin(x / 260.0) + 0.04 * (x - 800)
    g.forest_band(s, P, -10, 1630, fbase, lambda x: 1030, seed=9, ramp="conifer", step=0, light=lt, gullies=4,
                  height=(10, 22), width=(8, 13), group=(3, 8), gap=(6, 34), lit_min=17)
    g.forest_band(s, P, -10, 1630, lambda x: 758 + 22 * math.sin(x / 170.0 + 1.3) + 0.05 * (x - 800),
                  lambda x: 1030, seed=17, ramp="conifer", step=1, light=0, gullies=0,
                  height=(8, 15), width=(7, 11), group=(4, 9), gap=(4, 20))

    # ---- Chamonix grown on three tiers of the valley floor: meadow first, lanes, spruces behind, chalet clusters,
    # the Saint-Michel church as the landmark; thinning toward the edges
    vt = [(x, 778 + 5 * math.sin(x / 70.0) + 3 * math.sin(x / 23.0)) for x in range(-10, 1000, 10)]
    s.p(g.path(vt + [(990, 830), (990, 900), (-10, 900)]), P.ink("meadow", 1))
    lights = g.settlement(s, P, "alpine_chalet", [
        dict(y=788, x0=80, x1=880, w=12, n=11, centre=560),
        dict(y=800, x0=100, x1=840, w=14, n=9, centre=520),
        dict(y=814, x0=160, x1=740, w=17, n=6, centre=470, front_tree=False)],
        seed=77, tree_kind="mb-spruce", landmark=lambda s_, P_: g.church(s_, P_, 590, 814, 30, "alpine"))
    # the Montenvers rack train on the valley floor (red cars, warm window dashes at night)
    lights += g.train(s, P, 760, 822, cars=2, carw=26, h=10, body="#d22a2a" if not P.night else "#3a2448",
                      name="montenvers-train")
    if P.night:
        with g.mark(s, "town-lamps", "lights"):
            for (lx, ly) in lights[2::5][:6]:  # street lamps only beside lit houses (never on bare ground)
                g.lamp(s, P, lx + 7, ly + 9, r=2.2)
    else:
        g.smoke(s, P, 410, 784, h=26, seed=3, name="chimney-smoke")

    nmark = s.mark()
    # ---- the near slope of the Aiguilles Rouges: gneiss slabs lying along the slope, grass, snow patches
    npts = [(i * 4.0, eve.near_y(i)) for i in range(401)]
    nr = random.Random(12)
    ns = [(x, y + nr.uniform(-4, 4)) for x, y in npts[::3]]
    nearp = [(-10, 1030)] + ns + [(1610, ns[-1][1]), (1610, 1030)]
    s.p(g.path(nearp), P.ink("stone", 1))
    nc = s.clip(g.path(nearp))
    s.add(f'<g clip-path="url(#{nc})">')
    for k in range(6):
        x0 = 120 + k * 230 + nr.uniform(-40, 40)
        y0 = eve.near_y(min(400, int(x0 / 4))) + nr.uniform(22, 60)
        w = nr.uniform(130, 210)
        dy_ = eve.near_y(min(400, int((x0 + w) / 4))) - eve.near_y(min(400, int(x0 / 4)))
        body = [(x0, y0 + 18), (x0 + 12, y0), (x0 + w * 0.5, y0 + dy_ * 0.5 - 10), (x0 + w, y0 + dy_ - 6),
                (x0 + w + 10, y0 + dy_ + 14), (x0 + w * 0.6, y0 + dy_ * 0.6 + 34), (x0 + 20, y0 + 40)]
        s.p(g.path(body), P.ink("stone", 2))
        s.p(g.path([(x0 + 12, y0), (x0 + w * 0.5, y0 + dy_ * 0.5 - 10), (x0 + w, y0 + dy_ - 6),
                    (x0 + w * 0.6, y0 + dy_ * 0.6 + 20), (x0 + 18, y0 + 24)]), P.ink("stone", 0))
    for (x0, w) in [(-10, 260), (540, 200), (900, 160)]:
        y0 = eve.near_y(min(400, max(0, int(x0 / 4)))) + 4
        y1 = eve.near_y(min(400, int((x0 + w) / 4)))
        s.p(g.smooth_path([(x0, y0 + 12), (x0 + w * 0.3, y0), (x0 + w * 0.7, y0 + (y1 - y0) * 0.7), (x0 + w, y1 + 14),
                           (x0 + w * 0.5, y0 + 30)]), P.ink("meadow", 2))
    for (x0, y0, w) in [(820, 880, 90), (1060, 842, 70), (300, 880, 60)]:
        s.p(g.smooth_path([(x0, y0), (x0 + w * 0.5, y0 - 10), (x0 + w, y0 - 16), (x0 + w * 0.7, y0 - 4)]),
            P.ink("snow", 1))
    br = random.Random(23)
    for k in range(10):
        x0 = br.uniform(0, 1300)
        y0 = eve.near_y(min(400, int(x0 / 4))) + br.uniform(24, 200)
        if y0 > LW - 10:
            continue
        r = max(7.0, 7 + 0.05 * (y0 - 800) + br.uniform(0, 4))
        g.boulder(s, x0, y0, r, P.ink("stone", 0), P.ink("stone", 2), seed=k, light=lt)
    s.add("</g>")

    # ---- Lac Blanc: milky turquoise mirroring the near slope (partial reflection), broken lip, glints
    g.lake(s, P, LW, H, mirror_from=nmark, tint_alpha=0.9)
    g.waterline(s, P, LW, seed=41, ink=P.ink("stone", 2))
    if P.night:
        g.glints(s, P, app_to_design(610, 84)[0], LW + 8, H, 30, 120, seed=6, name="moon-glints", n=14)
    else:
        g.glints(s, P, 760, LW + 8, H, 40, 160, seed=6, name="sun-glints", n=12)

    # ---- the path to the refuge with two hikers (bigger than true), an ibex on a boulder, alpenrose
    trail = [(120, 900), (360, 884), (560, 866), (700, 852), (860, 838), (980, 822), (1030, 812)]
    left = [(x - 9 * (1 - i / 6) - 2, y) for i, (x, y) in enumerate(trail)]
    right = [(x + 9 * (1 - i / 6) + 2, y + 3) for i, (x, y) in enumerate(trail)]
    s.p(g.smooth_path(left + right[::-1]), P.ink("stone", 0) if not P.night else P.ink("stone", 1))
    with g.mark(s, "hikers", "people"):
        g.person(s, P, 560, 866, 30, coat="#d22a2a" if not P.night else P.ink("stone", 3), light=lt)
        g.person(s, P, 720, 851, 27, coat="#2a4aa8" if not P.night else P.ink("stone", 3), light=lt)
    bx, by = 400, 850
    s.p(g.smooth_path([(bx - 70, by + 40), (bx - 60, by - 10), (bx - 10, by - 30), (bx + 50, by - 22), (bx + 80, by + 40)]),
        P.ink("stone", 2))
    s.p(g.smooth_path([(bx - 60, by - 8), (bx - 10, by - 28), (bx + 50, by - 20), (bx + 20, by - 12)]), P.ink("stone", 0))
    with g.mark(s, "ibex", "animals"):
        g.quadruped(s, P, bx + 4, by - 24, 24, P.deep("wood"), "ibex", facing=1, lit=P.ink("wood", 1))
    # c2: alpenrose as low spreading shrubs (shade body, lit top on the sun side, flower clusters on the lit top
    # only), not domes sprinkled with dots
    for (rx, ry_, n) in [(200, 880, 5), (640, 878, 4), (880, 852, 4)]:
        rr = random.Random(rx)
        hump = [(rx - 46, ry_ + 6)]
        for k in range(7):
            t = k / 6
            hump.append((rx - 44 + 88 * t, ry_ - 6 - 12 * math.sin(math.pi * t) ** 0.8 - rr.uniform(0, 5)))
        hump.append((rx + 46, ry_ + 6))
        s.p(g.smooth_path(hump), P.ink("conifer", 2))
        lit_top = [(x + lt * -3, y + 1) for x, y in hump[1:-1]]
        lo = [(x - lt * 6, y + 9) for x, y in hump[-2:0:-1]]
        s.p(g.smooth_path(lit_top + lo), P.ink("conifer", 1))
        for _ in range(n):
            fx_ = rx + rr.uniform(-32, 32)
            fy_ = ry_ - 6 - 12 * math.sin(math.pi * (fx_ - rx + 44) / 88) ** 0.8 + rr.uniform(-1, 4)
            col = "#d8507a" if not P.night else "#4a3060"
            s.p(g.smooth_path([(fx_ - 6, fy_ + 2), (fx_ - 4, fy_ - 3), (fx_ + 1, fy_ - 4), (fx_ + 6, fy_ - 1),
                               (fx_ + 4, fy_ + 3)]), col)

    # ---- the Refuge du Lac Blanc: two wooden chalets on stone footings, balconies as two lines of light
    for (x, w, h) in [(1040, 64, 48), (1120, 50, 40)]:
        gy = eve.near_y(min(400, int((x - w / 2) / 4))) + 10
        s.rect(x - w / 2 - 2, gy - h * 0.3, w + 4, h * 0.3 + 6, P.ink("stone", 2))
        lights += g.house(s, P, x - w / 2, gy - h * 0.3, w, h * 0.7, roof="gable", wall="wood", roofk="slate",
                          pitch=0.38, eave=0.16, side=0.3, wins=3, door=False, seed=int(x))
        g.balcony(s, P, x - w / 2 - 3, gy - h * 0.62, w + 6, ink=P.ink("wood", 0))
    fx = 1175
    g.flag(s, P, fx, eve.near_y(int(fx / 4)) + 8, 92, FLAG_FR, vertical=True, w=30, name="tricolour")
    if not P.night:
        g.birds(s, P, [(1150, 430), (1180, 414), (1204, 436)], s=8, name="choughs")
    else:
        # headlamps on the Goûter route: climbers leaving the Goûter hut in the dark
        g.headlamps(s, P, [(994, 590), (974, 544), (958, 512)], name="gouter-headlamps")
    return s.text()


if __name__ == "__main__":
    if not os.environ.get("GA_OUT"):
        sys.exit("export GA_OUT=/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age first")
    g.render_set(build, PEAK, hours=("noon", "night"), wall_mode="dawn", frame=FRAME, layers=True)
