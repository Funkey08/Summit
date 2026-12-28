"""Carstensz Pyramid (Puncak Jaya, 4,884 m) from the Lakes Valley base camp, as a golden-age travel poster.

Run: GA_OUT=... nice uv run --with numpy --with pillow --with skia-python python carstensz.py
References: references/carstensz/notes.md; ref-4 (the serrated, fluted crest: a long saw-toothed wall, the summit
one tooth near its left end), ref-2 (pale limestone fluted into vertical ribs with black water streaks, tussock at
its foot), ref-1/ref-3 (the valley closed by dark bare karst ridges, a tarn below the walls), ref-5 inset (base camp:
coloured dome tents, a helicopter pad, a turquoise tarn). Culture (_culture/notes.md): expedition tents, helicopter
drops, Dani porters with bilum string bags, the Indonesian red-and-white flag; no trees at 4,240 m, only tussock.
The skyline is hand-traced from ref-4/notes (the data ridge, seen from 1.3 km, draws a smooth pyramid).
Moving elements are separate groups: motion-mist, motion-birds, motion-flag, motion-rotor, motion-glints,
motion-stars, motion-lights.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
from poster import Svg, path, smooth_path, stars, cloud_mass, rasterise, APP, WALL, OUT
from galib import glow  # stepped crisp halo rings (soft radial glows are banned)

PAL = {
    "noon": dict(
        sky=[(0, "#1d4f9c"), (0.55, "#5d93cf"), (1, "#cfe0ea")],
        wall="#b9bcc0", wall_sh="#8d929c", wall_lit="#e6e4dc", streak="#4a4c56", rust="#a88468",
        ledge="#f2efe6", karst="#5a5c62", karst2="#46484f", karst_lit="#7e7f84",
        scree="#a9a69e", scree_sh="#8a8880", moraine="#6e6c66",
        floor="#7a7a3e", floor2="#646632", straw="#c8b46a", gravel="#b8b2a2", moss="#5e8a3a", path="#c9c2ae",
        tarn=[(0, "#7fb8b0"), (1, "#4f8e8c")], tarn_tint="#5aa29c", shore="#d6d0bc",
        mist="#f6f6f2", mist_sh="#c9ced8",
        tents=["#e07a22", "#f0c230", "#3f8a4a", "#d8452e"], tent_sh="#00000033",
        heli="#d8d4cc", heli_sh="#8a8a8a", heli_band="#c8382c", glass="#2a3a4a",
        person="#3a3030", bilum=["#c8382c", "#e0a830", "#3f7a4a"], flag=("#d42a2a", "#f6f4ee"), pole="#3a3434",
        bird="#2c2a30", lamp=None, moon=None, light="left", glint="#e8f4f0"),
    "night": dict(
        sky=[(0, "#070b2c"), (0.6, "#18205a"), (1, "#36407e")],
        wall="#8a90bc", wall_sh="#555c92", wall_lit="#c8cdea", streak="#272c5a", rust="#6a6a96",
        ledge="#dfe2f6", karst="#1c1f46", karst2="#14163a", karst_lit="#2e3262",
        scree="#5c6294", scree_sh="#454a80", moraine="#2a2e5c",
        floor="#262a4e", floor2="#1e2244", straw="#4a4e78", gravel="#4a4e7a", moss="#1e2a4c", path="#565a86",
        tarn=[(0, "#3a4682"), (1, "#1c2452")], tarn_tint="#202a60", shore="#5a5e8c",
        mist="#8a90c4", mist_sh="#5c6298",
        tents=["#ffb84a", "#ffd36a", "#e6a84a", "#ff9c4a"], tent_sh="#00000055",
        heli="#4a4e7c", heli_sh="#2e325e", heli_band="#4a2e50", glass="#141838",
        person="#0e0e22", bilum=["#3a2440", "#4a4030", "#243a3a"], flag=("#4a2440", "#7a7ea8"), pole="#0e0e22",
        bird=None, lamp="#ffcf6a", moon=(1420, 118), light="right", glint="#e9e6c8"),
    "dawn": dict(
        sky=[(0, "#2a3480"), (0.45, "#7a62a6"), (0.8, "#eca486"), (1, "#f8d29a")],
        wall="#c8a49a", wall_sh="#8a7690", wall_lit="#f6c6a0", streak="#4e3e52", rust="#b0745a",
        ledge="#ffe2c8", karst="#4a3a4c", karst2="#3a2e40", karst_lit="#6a5060",
        scree="#a88a8c", scree_sh="#88707e", moraine="#5a4a56",
        floor="#5e5a3a", floor2="#4c4832", straw="#d0a870", gravel="#a8908a", moss="#5a6a3a", path="#c0a496",
        tarn=[(0, "#e8b4a0"), (1, "#8a7a9a")], tarn_tint="#b08a98", shore="#d0b4a4",
        mist="#ffe0c8", mist_sh="#c89aaa",
        tents=["#e07a22", "#f0c230", "#3f8a4a", "#d8452e"], tent_sh="#00000033",
        heli="#d8c4bc", heli_sh="#8a7a84", heli_band="#c03a30", glass="#3a3048",
        person="#2e2428", bilum=["#c8382c", "#e0a830", "#3f7a4a"], flag=("#d42a2a", "#f6eee6"), pole="#2e2428",
        bird="#2e2630", lamp=None, moon=None, light="left", glint="#fff0d8"),
}

# hand-traced crest (design px, 1600 wide) from ref-4 + notes: the wall's east end falls away to the left, the
# summit is one tooth near the left of the climbing section, then a long, roughly level saw-toothed crest
# c3 redraw (lead 05:08: the c2 wall read as organ pipes): ONE massif with a jagged skyline of a few pointed
# summits -- Carstensz Pyramid (960, 92), a deep notch, the second summit, then the ridge stepping down east --
# cut into 3-4 facets of very different width by slanted aretes, crossed by long steep bedding ledges (ref-4, ref-1)
CREST = [(300, 540), (360, 506), (420, 478), (470, 452), (520, 418), (560, 392), (600, 372), (640, 340), (664, 348),
         (690, 360), (722, 318), (760, 270), (790, 252), (812, 236), (834, 250), (850, 262), (880, 206), (905, 170),
         (930, 128), (960, 92), (978, 110), (992, 104), (1012, 140), (1040, 178), (1062, 160), (1086, 140), (1110, 126),
         (1132, 146), (1160, 168), (1188, 162), (1214, 176), (1250, 204), (1286, 196), (1320, 186), (1352, 212),
         (1400, 236), (1430, 230), (1470, 252), (1540, 274), (1610, 292)]
FOOT = 560
# aretes / facet edges: (crest x, list of (x, y) down to the foot); kinked, slanted, never parallel
ARETES = [
    (640, [(640, 340), (626, 420), (632, 500), (610, 640)]),
    (812, [(812, 236), (790, 330), (800, 430), (770, 640)]),
    (960, [(960, 92), (975, 220), (1000, 380), (996, 480), (1020, 640)]),
    (1040, [(1040, 178), (1060, 300), (1068, 440), (1090, 640)]),
    (1110, [(1110, 126), (1140, 260), (1170, 420), (1200, 640)]),
    (1320, [(1320, 186), (1312, 330), (1340, 470), (1336, 640)]),
]
# facet tones between consecutive edges (west end, ..., east end): lit faces broad, shade faces narrower
FACETS = ["wall", "wall_lit", "lit2", "wall_sh", "lit2", "deep_sh", "wall"]


def mo(s, name, group):
    """Open a motion mark (galib.mark's comment format, so galib.split_layers() cuts it out as a layer)."""
    s.add(f'<!--mark:{name}:{group}--><g id="m-{name}" data-motion="{group}">')


def mc(s, name):
    s.add(f'</g><!--/mark:{name}-->')


def mix(a, b, t):
    pa = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    pb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{int(round(x + (y - x) * t)):02x}" for x, y in zip(pa, pb))


def crest_y(x):
    for (x0, y0), (x1, y1) in zip(CREST, CREST[1:]):
        if x0 <= x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return CREST[-1][1] if x > CREST[-1][0] else CREST[0][1]


def _edge_pts(i):
    """Facet edge i (0 = west end, len(ARETES)+1 = east end) as a top-to-bottom polyline."""
    if i == 0:
        return [(270, crest_y(270)), (270, 660)]
    if i > len(ARETES):
        return [(1640, crest_y(1640)), (1640, 660)]
    pts = list(ARETES[i - 1][1])
    return pts + [(pts[-1][0], 660)]


def wall_massif(s, c):
    lit2 = mix(c["wall_lit"], c["wall"], 0.38) if not c["moon"] else c["wall_lit"]
    deep_sh = mix(c["wall_sh"], c["streak"], 0.32) if not c["moon"] else c["wall_sh"]  # night: fewer inks, fewer blend specks
    tone = {"wall": c["wall"], "wall_lit": c["wall_lit"], "lit2": lit2, "wall_sh": c["wall_sh"], "deep_sh": deep_sh}
    wd = path(CREST + [(1640, crest_y(1640)), (1640, 660), (270, 660), (270, crest_y(270))])
    s.p(wd, c["wall"])
    s.add('<g class="wdetail">')  # facets/beds/gullies: left out of the night tarn mirror (specks)
    g = random.Random(305)
    DIP = 0.42  # beds rise to the east (down to the west), steep and long
    # bedding planes: uneven spacing, long runs, each with its own thickness; ends taper
    beds = []
    b = 96
    for gap in [44, 70, 34, 92, 52, 40, 78, 58, 36, 66, 48, 84, 40, 60, 54]:
        b += gap
        x0 = g.uniform(260, 700)
        x1 = g.uniform(1150, 1660)
        if g.random() < 0.3:  # some beds break off mid-wall
            x1 = x0 + g.uniform(300, 600)
        beds.append((b, x0, x1, g.uniform(7, 13), g.uniform(4, 6)))
    for i, key in enumerate(FACETS):
        ea, eb = _edge_pts(i), _edge_pts(i + 1)
        xa, xb = ea[0][0], eb[0][0]
        top = [(x, crest_y(x)) for x in range(int(xa) + 4, int(xb) - 3, 6)]
        poly = [ea[0]] + top + eb + ea[::-1][:-1]
        col = tone[key]
        s.p(path(poly), col)
        lit = key in ("wall_lit", "lit2", "wall")
        cid = s.clip(path(poly))
        s.add(f'<g clip-path="url(#{cid})">')
        off = g.uniform(-9, 9)  # each facet stands at its own depth: the beds jump a little at the aretes
        under = c["wall_sh"] if lit else mix(c["wall_sh"], c["streak"], 0.55)  # two bed inks only (night aliasing)
        if c["moon"]:  # night: a near step of the facet's own ink, so edge blends never pass through another ink
            under = {c["wall_lit"]: c["wall"], c["wall"]: c["wall_sh"]}.get(col, c["karst_lit"])  # one value step down
        lip = mix(col, c["ledge"], 0.75)
        s.add('<g class="beds">')
        for (bb, x0, x1, th, lp) in (beds if not os.environ.get("CZ_NOBEDS") else []):
            if x1 < xa - 20 or x0 > xb + 20:
                continue
            y = lambda x: bb + off + DIP * (960 - x)
            L = x1 - x0
            n = max(4, int(L / 40))
            upper, lower = [], []
            for k in range(n + 1):
                x = x0 + L * k / n
                tp = min(1.0, (x - x0) / 60, (x1 - x) / 60)  # tapered ends
                upper.append((x, y(x)))
                lower.append((x, y(x) + th * max(tp, 0.05)))
            s.p(path(upper + lower[::-1]), under)
            if lit and not c["moon"]:  # night: no lips (thin moonlit diagonals alias into specks)
                lp_up = [(x, yy - lp * min(1.0, (x - x0) / 80, (x1 - x) / 80)) for x, yy in upper]
                s.p(path(lp_up + upper[::-1]), lip)
        s.add("</g></g>")
    # two deep gullies from the notches, narrow at the top and widening to a blunt foot, slanting with the beds
    deep = mix(c["wall_sh"], c["streak"], 0.55) if not c["moon"] else c["karst_lit"]
    for (pts, w0, w1) in [([(690, 360), (680, 430), (700, 520), (706, 600)], 8, 40),
                          ([(1040, 178), (1052, 260), (1062, 360), (1070, 470), (1084, 600)], 3, 28)]:
        n = len(pts) - 1
        left = [(x - (w0 + (w1 - w0) * k / n) * 0.45, y) for k, (x, y) in enumerate(pts)]
        right = [(x + (w0 + (w1 - w0) * k / n) * 0.55, y) for k, (x, y) in enumerate(pts)]
        s.p(path(left + right[::-1]), deep)
    # black water streaks (ref-2): two broad stains hanging from a ledge down a lit face, tapered
    # anchored at the crest (cut by the skyline), broad, ending in a blunt foot on a ledge
    for (x, ln, w) in []:  # c3: dropped -- any crest-hung vertical stain reads as a pillar/strip again
        st = mix(c["wall"], c["streak"], 0.5)
        y0 = crest_y(x) - 10
        s.p(path([(x - w * 0.5, y0), (x + w * 0.5, y0), (x + w * 0.62 + ln * 0.05, y0 + ln * 0.7), (x + w * 0.4 + ln * 0.08, y0 + ln),
                  (x - w * 0.45 + ln * 0.08, y0 + ln * 0.92), (x - w * 0.6 + ln * 0.04, y0 + ln * 0.5)]), st)
    s.add('</g><!--/wdetail-->')


def talus(s, c):
    # one continuous talus slope rising to the wall's foot: tongues reach up the gullies, fall-line streaks,
    # fallen blocks; its lower edge breaks into moraine
    def top(x):
        y = 590 + 8 * math.sin(x * 0.013) + 5 * math.sin(x * 0.041)
        for (ax, half, up) in [(700, 150, 38), (1086, 170, 50), (880, 130, 16), (1350, 170, 26), (520, 160, 18)]:
            u = abs(x - ax) / half
            if u < 1:
                y -= up * (1 + math.cos(math.pi * u)) / 2  # broad low swells (tall cones read as pyramids)
        return y
    xs = list(range(300, 1641, 12))
    s.p(path([(x, top(x)) for x in xs] + [(1640, 670), (300, 670)]), c["scree"])
    g = random.Random(71)
    # fall-line streaks: darker strips narrow at the top, widening and spreading down-slope
    for (sx, w) in [(742, 9), (1124, 12), (980, 7), (1250, 8), (590, 7), (1440, 8)]:
        ty = top(sx) + 6
        fy = 664
        spread = (sx - 960) * 0.06
        s.p(path([(sx - 2, ty), (sx + 2, ty), (sx + spread + w, fy), (sx + spread - w * 0.6, fy)]), c["scree_sh"])
    # moraine lip: dark, wavy top, joins the valley floor
    mor = [(x, 636 + 7 * math.sin(x * 0.019 + 1.3) + 4 * math.sin(x * 0.057)) for x in range(300, 1641, 20)]
    s.p(smooth_path(mor, close=False) + " L1640,670 L300,670 Z", c["moraine"])
    for k in range(26):
        bx = g.uniform(330, 1560)
        by = g.uniform(top(bx) + 14, 650)
        r = 3 + (by - 560) * 0.08 + g.uniform(0, 3)
        s.p(path([(bx - r * 1.3, by), (bx - r, by - r * 0.8), (bx + r * 0.3, by - r), (bx + r * 1.2, by - r * 0.4), (bx + r * 1.3, by)]),
            c["karst"] if by > 630 else c["moraine"])
        s.p(path([(bx - r, by - r * 0.8), (bx + r * 0.3, by - r), (bx + r * 0.5, by - r * 0.5), (bx - r * 0.6, by - r * 0.45)]),
            c["karst_lit"] if by > 630 else c["scree_sh"])


def build(mode, W, H):
    c = PAL[mode]
    s = Svg(W, H)
    lt = -1 if c["light"] == "left" else 1  # side the light comes from
    m0 = s.mark()
    s.rect(0, 0, W, H, s.vgrad(c["sky"], 0, 620))
    if c["moon"]:
        mx, my = c["moon"]
        mo(s, "stars", "stars")
        stars(s, random.Random(11), 230, 430,
              avoid=lambda x, y: math.hypot(x - mx, y - my) < 80 or y > crest_y(x) - 8)
        mc(s, "stars")
        for rr, a in ((92, 0.07), (66, 0.09)):  # crisp stepped rings, no soft glow
            s.circle(mx, my, rr, "#cfc9f0", f'fill-opacity="{a}"')
        s.circle(mx, my, 38, "#fbf3d6")

    # ---- the wall (c3): ONE massif, facets of very different width split by slanted aretes, long steep bedding
    # ledges running across the whole wall (the limestone dips steeply, ref-4/ref-1), two deep gullies, two water
    # streaks; then one talus slope rising to the wall's foot with tongues up the gullies
    wall_massif(s, c)
    talus(s, c)

    # ---- the valley sides: dark bare karst ridges and cliffs (ref-1, ref-3), nearer than the wall; bedded
    # limestone in irregular broken steps, not even stripes
    def karst(pts, seed, dip):
        d = path(pts)
        s.p(d, c["karst"])
        kc = s.clip(d)
        s.add(f'<g clip-path="url(#{kc})">')
        gk = random.Random(seed)
        xs = [p[0] for p in pts]
        xa, xb = min(xs), max(xs)
        y = min(p[1] for p in pts) + 20
        while y < 680:
            x = gk.uniform(xa - 60, xb - 80)
            ln = gk.uniform(80, 260)
            t = gk.uniform(5, 12)
            s.p(path([(x, y), (x + ln, y + ln * dip), (x + ln - 8, y + ln * dip + t), (x + 10, y + t * 0.8)]),
                c["karst_lit"] if gk.random() < 0.55 else c["karst2"])
            y += gk.uniform(18, 40)
        s.add("</g>")
    karst([(-10, 372), (40, 362), (90, 368), (150, 380), (200, 376), (260, 392), (330, 424), (380, 446), (430, 490),
           (480, 540), (560, 612), (620, 664), (-10, 664)], 8, 0.22)
    karst([(1610, 430), (1566, 438), (1520, 468), (1470, 480), (1420, 516), (1370, 550), (1320, 590), (1270, 640),
           (1250, 664), (1610, 664)], 12, -0.2)
    mirror_src = s.since(m0)
    import re
    # the squeezed mirror (K 0.16) turns the bedding ledges and stars into specks: mirror the masses only
    mirror_src = re.sub(r'<g class="beds">.*?</g>', '', mirror_src, flags=re.S)
    mirror_src = re.sub(r'<!--mark:stars:stars-->.*?<!--/mark:stars-->', '', mirror_src, flags=re.S)

    # ---- mist wrapping the crest at the right (ref-4, ref-6): late-morning cloud against the face
    # (no cloud: a cloud_mass on the crest read as a floating flat-bottomed lens at every hour; the mornings are clear)

    # ---- the valley floor: olive tussock, straw tips, gravel flats
    fl = smooth_path([(-10, 640), (300, 646), (620, 652), (900, 648), (1200, 652), (1610, 640)], close=False) \
        + f" L1610,{H + 10} L-10,{H + 10} Z"
    s.p(fl, c["floor"])
    fcl = s.clip(fl)
    s.add(f'<g clip-path="url(#{fcl})">')
    g2 = random.Random(9)
    # patches of straw-tipped tussock and darker wet moss: irregular lenses, wider and taller nearer
    for k in range(20):
        y = 650 + (g2.random() ** 1.3) * 380
        x = g2.uniform(-60, 1620)
        sc = 0.5 + (y - 650) / 200
        w, h = g2.uniform(30, 90) * sc, g2.uniform(3, 6) * sc
        col = c["straw"] if g2.random() < 0.45 else c["floor2"]
        s.p(smooth_path([(x - w, y), (x - w * 0.4, y - h), (x + w * 0.3, y - h * 0.8), (x + w, y), (x + w * 0.2, y + h * 0.5),
                         (x - w * 0.5, y + h * 0.4)]), mix(c["floor"], col, 0.6))
    # a stream on gravel leaving the tarn toward the left (notes: streams on gravel flats)
    s.p(smooth_path([(300, 734), (238, 766), (150, 786), (60, 826), (-10, 846), (-10, 868), (72, 850), (168, 808), (260, 786), (318, 744)]),
        c["gravel"])
    s.p(smooth_path([(298, 740), (236, 772), (150, 794), (60, 834), (-10, 854), (-10, 862), (66, 845), (162, 803), (254, 781), (308, 746)]),
        c["tarn"][1][1])
    # two small tarns further down the valley floor with gravel shores, and green moss cushions by the water
    for (x, y, w, h) in [(1190, 828, 70, 12), (1010, 872, 50, 9)]:
        s.p(smooth_path([(x - w - 8, y), (x - w * 0.4, y - h - 4), (x + w * 0.5, y - h - 3), (x + w + 8, y), (x + w * 0.3, y + h + 4),
                         (x - w * 0.5, y + h + 3)]), c["floor2"])
        s.p(smooth_path([(x - w, y), (x - w * 0.4, y - h), (x + w * 0.5, y - h + 1), (x + w, y), (x + w * 0.3, y + h),
                         (x - w * 0.5, y + h - 1)]), s.vgrad(c["tarn"], y - h, y + h))
    # scree aprons and moraine spilling from the wall's foot into the meadow (one apron per big gully, varied)
    ga = random.Random(23)
    s.add("</g>")  # the aprons spill over the meadow's top edge: draw them outside its clip
    for (ax, half, reach) in []:  # fans dropped: at this distance they read as jars/shells
        pts = [(ax - half, 640)]
        for k in range(1, 8):
            u = k / 8
            pts.append((ax - half + 2 * half * u, 640 + reach * math.sin(math.pi * u) ** 0.8 + ga.uniform(-4, 4)))
        pts.append((ax + half, 640))
        # the apron runs up through the moraine to the scree sheet as one broad fan (wide where it leaves the
        # rock; no centre split, which reads as a pyramid)
        s.p(smooth_path(pts + [(ax + half * 0.7, 610), (ax + half * 0.55, 592), (ax - half * 0.55, 592), (ax - half * 0.7, 610)]), c["scree"])
        for k in range(3):
            sx = ax + half * (k - 1) * ga.uniform(0.3, 0.5)
            s.p(path([(sx - 2, 596), (sx + 2, 596), (sx + (sx - ax) * 0.4 + 3, 634 + reach * 0.6), (sx + (sx - ax) * 0.4 - 3, 634 + reach * 0.6)]),
                c["scree_sh"])
    for k in range(10):  # fallen blocks at the aprons' feet
        bx = ga.choice([700, 880, 1110]) + ga.uniform(-110, 110)
        by = 660 + ga.uniform(0, 30)
        r = ga.uniform(6, 11)
        s.p(path([(bx - r * 1.3, by), (bx - r, by - r * 0.8), (bx + r * 0.4, by - r), (bx + r * 1.2, by - r * 0.4), (bx + r * 1.3, by)]), c["moraine"])
        s.p(path([(bx - r, by - r * 0.8), (bx + r * 0.4, by - r), (bx + r * 0.5, by - r * 0.5), (bx - r * 0.6, by - r * 0.45)]), c["karst_lit"])
    s.add(f'<g clip-path="url(#{fcl})">')
    gm_ = random.Random(61)
    for _ in range(16):
        x = gm_.choice([1190, 1010, 330, 120]) + gm_.uniform(-110, 110)
        y = {1190: 846, 1010: 886, 330: 760, 120: 830}.get(min((1190, 1010, 330, 120), key=lambda v: abs(v - x)), 800) + gm_.uniform(-8, 14)
        r = 5 + (y - 700) * 0.04
        s.p(smooth_path([(x - r * 1.4, y), (x - r, y - r * 0.8), (x, y - r), (x + r, y - r * 0.8), (x + r * 1.4, y)]), c["moss"])
    s.add("</g>")

    # ---- the tarn: milky turquoise, gravel shore, a squeezed mirror of the wall (only its rows above the foot)
    td = smooth_path([(250, 712), (330, 694), (470, 690), (560, 682), (700, 688), (800, 684), (930, 698), (1010, 716),
                      (970, 734), (860, 744), (780, 740), (640, 758), (520, 752), (420, 756), (300, 740)])
    s.p(smooth_path([(240, 716), (320, 690), (470, 686), (560, 678), (700, 684), (800, 680), (940, 696), (1022, 716),
                     (980, 738), (866, 748), (780, 746), (640, 764), (520, 756), (414, 762), (292, 744)]), c["floor2"])
    s.p(td, s.vgrad(c["tarn"], 684, 760))
    tc = s.clip(td)
    wy, K = 686, 0.16
    if os.environ.get("CZ_NOMIRROR"):
        mirror_src = ""
    if c["moon"]:  # night: the squeezed mirror of the wall aliased into ~600 specks (1209 -> ~630): the tarn at
        mirror_src = ""  # night is its own dark gradient with moon glints, no mirror
    s.add(f'<g clip-path="url(#{tc})"><g transform="translate(0,{wy + K * 600:.1f}) scale(1,{-K})">{mirror_src}</g>'
          f'<rect x="0" y="{wy}" width="{W}" height="100" fill="{c["tarn_tint"]}" fill-opacity="0.45"/></g>')
    # a broken natural shore: gravel spits, shore rocks half in the water, reed/sedge beds at the inlets
    for (x0, x1, y) in [(300, 380, 744), (560, 640, 760), (860, 940, 742), (440, 520, 690), (760, 820, 686)]:
        s.p(smooth_path([(x0, y), (x0 + (x1 - x0) * 0.3, y - 4), (x1, y - 1), (x1 - 6, y + 4), (x0 + 10, y + 4)]), c["gravel"])
    gs = random.Random(44)
    for (x, y) in [(262, 716), (352, 742), (612, 760), (700, 684), (836, 744), (1000, 716), (930, 700), (480, 754), (520, 688)]:
        r = gs.uniform(7, 11)
        s.p(path([(x - r * 1.3, y + 1), (x - r, y - r * 0.7), (x + r * 0.3, y - r), (x + r * 1.2, y - r * 0.4), (x + r * 1.4, y + 1)]),
            c["karst"])
        s.p(path([(x - r, y - r * 0.7), (x + r * 0.3, y - r), (x + r * 0.5, y - r * 0.5), (x - r * 0.5, y - r * 0.4)]), c["karst_lit"])
    for (x0, y0, n) in [(250, 722, 7), (960, 728, 6), (700, 762, 5), (380, 690, 4)]:
        for k in range(n):
            bx = x0 + k * 5 + gs.uniform(-1.5, 1.5)
            hh = gs.uniform(9, 16)
            s.p(path([(bx - 2.6, y0), (bx + gs.uniform(-3, 3), y0 - hh), (bx + 2.6, y0)]), c["moss"] if k % 2 else c["floor2"])
    mo(s, "tarn-glints", "glints")
    gg = random.Random(3)
    for k in range(14):
        x = gg.uniform(320, 960)
        y = gg.uniform(712, 748)
        ln = gg.uniform(8, 22)
        s.p(f"M{x - ln / 2:.1f},{y:.1f} Q{x:.1f},{y - 1.2:.1f} {x + ln / 2:.1f},{y:.1f} Q{x:.1f},{y + 0.9:.1f} {x - ln / 2:.1f},{y:.1f} Z",
            c["glint"], 'fill-opacity="0.7"')
    mc(s, "tarn-glints")

    # ---- gravel path from the foot of the frame to the camp
    s.p(smooth_path([(600, H + 10), (640, 940), (760, 860), (900, 800), (1040, 770), (1110, 752), (1124, 756),
                     (1060, 780), (930, 820), (810, 878), (712, 950), (700, H + 10)]), c["path"])

    # ---- base camp: dome tents, a long mess tent, the helicopter on its gravel pad, the flag (ref-5 inset)
    s.p(smooth_path([(1060, 752), (1200, 736), (1420, 740), (1500, 760), (1380, 776), (1150, 774)]), c["gravel"])

    def dome(x, y, w, col):
        h = w * 0.55
        s.p(f"M{x - w / 2:.1f},{y:.1f} C{x - w / 2:.1f},{y - h * 1.2:.1f} {x + w / 2:.1f},{y - h * 1.2:.1f} {x + w / 2:.1f},{y:.1f} Z", col)
        sx = x + (w * 0.05 if lt < 0 else -w * 0.45)
        s.p(f"M{x:.1f},{y - h * 0.9:.1f} C{x + w * 0.4 * -lt:.1f},{y - h * 0.8:.1f} {x + w / 2 * -lt:.1f},{y - h * 0.3:.1f} {x + w / 2 * -lt:.1f},{y:.1f} L{x:.1f},{y:.1f} Z",
            mix(col, "#000000", 0.18))
        s.p(f"M{x - w * 0.12:.1f},{y:.1f} Q{x:.1f},{y - h * 0.7:.1f} {x + w * 0.12:.1f},{y:.1f} Z", mix(col, "#000000", 0.4))
        if c["lamp"]:
            glows.append((x, y - h * 0.4, w * 0.9))
    glows = []
    # mess tent: a long ridge tent, pale yellow
    mx0, my0 = 1150, 752
    s.p(path([(mx0, my0), (mx0 + 6, my0 - 18), (mx0 + 56, my0 - 20), (mx0 + 64, my0)]), c["tents"][1])
    s.p(path([(mx0 + 30, my0 - 19), (mx0 + 56, my0 - 20), (mx0 + 64, my0), (mx0 + 34, my0)]), mix(c["tents"][1], "#000000", 0.16))
    s.rect(mx0 + 12, my0 - 10, 10, 10, mix(c["tents"][1], "#000000", 0.45))
    tents = [(1100, 760, 24, 0), (1240, 748, 20, 2), (1268, 754, 22, 0), (1300, 746, 18, 3), (1334, 758, 24, 1), (1372, 752, 20, 2)]
    for (tx, ty, tw, ci) in tents:
        dome(tx, ty, tw, c["tents"][ci])
    if c["lamp"]:  # the lit tents glow (a moving mark: they flicker), the mess-tent door is lit
        mo(s, "camp-lights", "lights")
        for (gx, gy, gr_) in glows:
            glow(s, gx, gy, gr_, c["lamp"], a0=0.3, steps=2)
        s.rect(mx0 + 12, my0 - 10, 10, 10, c["lamp"])
        mc(s, "camp-lights")
    # the flag on its pole by the mess tent (Indonesian red over white)
    s.rect(1226, 690, 2.2, 60, c["pole"])
    mo(s, "camp-flag", "flags")
    s.p("M1228,691 Q1240,688 1254,692 L1254,700 Q1240,697 1228,700 Z", c["flag"][0])
    s.p("M1228,700 Q1240,697 1254,700 L1254,708 Q1240,705 1228,708 Z", c["flag"][1])
    mc(s, "camp-flag")
    # helicopter (a light single-rotor machine, 13 m = ~60 px here) on the pad
    hx, hy = 1440, 762
    s.p(smooth_path([(hx - 30, hy - 6), (hx - 22, hy - 22), (hx + 2, hy - 26), (hx + 18, hy - 20), (hx + 20, hy - 8),
                     (hx + 4, hy - 4)]), c["heli"])
    s.p(path([(hx + 16, hy - 18), (hx + 58, hy - 16), (hx + 60, hy - 24), (hx + 64, hy - 24), (hx + 62, hy - 12),
              (hx + 18, hy - 10)]), c["heli"])
    s.p(path([(hx - 28, hy - 12), (hx + 60, hy - 16), (hx + 60, hy - 13), (hx - 26, hy - 9)]), c["heli_band"])
    s.p(smooth_path([(hx - 26, hy - 9), (hx - 20, hy - 20), (hx - 6, hy - 22), (hx - 8, hy - 9)]), c["glass"])
    s.rect(hx - 26, hy - 1, 44, 2, c["heli_sh"])
    s.rect(hx - 1, hy - 30, 2, 5, c["heli_sh"])
    mo(s, "rotor", "trains")
    s.rect(hx - 44, hy - 31, 88, 2, c["heli_sh"])
    mc(s, "rotor")

    # ---- Dani porters with bilum string bags walking the path to camp (_culture: Dani/Moni porters, bilum)
    def person(x, y, h, bag):
        s.p(smooth_path([(x - h * 0.12, y), (x - h * 0.14, y - h * 0.6), (x, y - h * 0.72), (x + h * 0.14, y - h * 0.6),
                         (x + h * 0.12, y)]), c["person"])
        s.circle(x, y - h * 0.84, h * 0.12, c["person"])
        s.p(smooth_path([(x - h * 0.05, y - h * 0.78), (x - h * 0.34, y - h * 0.62), (x - h * 0.36, y - h * 0.3),
                         (x - h * 0.1, y - h * 0.28)]), bag)
    porters = [] if c["lamp"] else [(924, 812, 22), (968, 795, 20), (1010, 782, 18), (850, 852, 26)]  # at 21:00 they are in camp
    for k, (x, y, h) in enumerate(porters):
        person(x, y, h, c["bilum"][k % 3])

    # ---- foreground: big tussock clumps (Deschampsia klossii) and an angular fluted limestone block at the right
    def tussock(x, y, r, seed):
        # a Deschampsia clump: a dark rounded base with arching blades fountaining out, straw tips on the lit side
        gt = random.Random(seed)
        s.p(smooth_path([(x - r * 0.9, y), (x - r * 0.7, y - r * 0.32), (x, y - r * 0.42), (x + r * 0.7, y - r * 0.32), (x + r * 0.9, y)]),
            c["floor2"])
        n = 6 if r < 30 else 9
        for k in range(n):
            u = (k + 0.5) / n * 2 - 1  # -1..1 across the clump
            bx = x + u * r * 0.5
            by = y - r * 0.25
            ang = u * 1.15 + gt.uniform(-0.12, 0.12)
            ln = r * gt.uniform(0.85, 1.25) * (1 - 0.25 * abs(u))
            tx, ty = bx + math.sin(ang) * ln * 1.1, by - math.cos(ang) * ln * 0.9 + abs(u) * ln * 0.35
            cx, cy = bx + math.sin(ang) * ln * 0.3, by - ln * 0.75
            wb = r * 0.09
            lit_side = (u * -lt) > 0
            col = c["straw"] if lit_side else mix(c["straw"], c["floor2"], 0.55)
            s.p(f"M{bx - wb:.1f},{by:.1f} Q{cx - wb:.1f},{cy:.1f} {tx:.1f},{ty:.1f} Q{cx + wb:.1f},{cy + wb:.1f} {bx + wb:.1f},{by:.1f} Z", col)
    rt = random.Random(77)
    for k in range(14):  # tussock clumps across the floor, in groups of 2-4, sized by depth
        x = rt.uniform(0, 1600)
        y = rt.uniform(680, 900)
        if 230 < x < 1040 and 676 < y < 772 or (1040 < x < 1520 and y < 800) or (560 < x < 1000 and y > 780):
            continue
        for j in range(rt.randint(2, 4)):
            yy = y + rt.uniform(-6, 8)
            tussock(x + rt.uniform(-30, 30) * (1 + (yy - 680) / 200), yy, 9 + (yy - 660) * 0.06, rt.randint(0, 999))
    for (x, y, r) in [(90, 1000, 90), (250, 1030, 64), (-20, 920, 60), (1180, 1010, 60)]:
        tussock(x, y, r, int(x + 1000))
    # the near karst outcrop: dark bedded limestone in tilted slabs (not the wall's pattern), lit tops
    bd = path([(1300, H + 10), (1314, 950), (1350, 900), (1404, 876), (1460, 868), (1512, 846), (1570, 840),
               (1610, 830), (1610, H + 10)])
    s.p(bd, c["karst"])
    bcl = s.clip(bd)
    s.add(f'<g clip-path="url(#{bcl})">')
    for (y0, x0, x1, th, col) in [(872, 1390, 1610, 16, "karst_lit"), (930, 1330, 1610, 12, "karst2"),
                                  (960, 1300, 1560, 20, "karst_lit"), (1004, 1290, 1610, 10, "karst2")]:
        s.p(path([(x0, y0), (x1, y0 - (x1 - x0) * 0.12), (x1, y0 - (x1 - x0) * 0.12 + th), (x0 + 12, y0 + th)]), c[col])
    s.p(path([(1300, H + 10), (1314, 950), (1350, 900), (1370, 940), (1356, H + 10)]), c["karst2"])
    s.add("</g>")
    tussock(1300, H + 4, 80, 4242)

    # ---- birds: a few alpine pipits crossing below the wall (noon/dawn)
    if c["bird"]:
        mo(s, "pipits", "birds")
        for (bx, by, b) in [(660, 470, 7), (690, 458, 6), (720, 476, 5)]:
            s.p(f"M{bx - b},{by - b * 0.3} Q{bx - b * 0.4},{by - b * 0.6} {bx},{by} Q{bx + b * 0.4},{by - b * 0.6} {bx + b},{by - b * 0.3} "
                f"Q{bx + b * 0.4},{by - b * 0.2} {bx},{by + b * 0.25} Q{bx - b * 0.4},{by - b * 0.2} {bx - b},{by - b * 0.3} Z", c["bird"])
        mc(s, "pipits")
    return s.text()


def render(peak, build_fn, wall_mode):
    sd = os.path.expanduser("~/.hermes/cache/scratch/G-4")
    os.makedirs(sd, exist_ok=True)
    jobs = [("noon", "h12.00"), ("night", "h21.00")] + ([("dawn", "h06.00")] if wall_mode == "dawn" else [])
    for mode, hh in jobs:
        svg = build_fn(mode, APP[0], APP[1])
        with open(f"{sd}/{peak}-{mode}.svg", "w") as f:
            f.write(svg)
        for (ow, oh, suf) in [(1280, 820, ""), (2560, 1640, "@2x")]:
            out = f"{OUT}/{peak}-{hh}-app{suf}.png"
            rasterise(svg, APP[0], APP[1], ow, oh, out)
            print(out)
    svg = build_fn(wall_mode, WALL[0], WALL[1])
    out = f"{OUT}/wallpaper/{peak}.png"
    rasterise(svg, WALL[0], WALL[1], WALL[2], WALL[3], out)
    print(out)


if __name__ == "__main__":
    import galib
    galib.render_set(build, "carstensz", hours=("noon", "night"), wall_mode="noon", layers=True)  # c3: dawn dropped (inks 7)
