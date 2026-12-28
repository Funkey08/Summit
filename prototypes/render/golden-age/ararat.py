"""Mount Ararat from Khor Virap (Armenia), as a golden-age travel poster (night 2026-12-28, slot 3).

Run: export GA_OUT=<night>/renders/golden-age; nice uv run --with numpy --with pillow --with skia-python python ararat.py
References: references/ararat/ref-6 (Khor Virap with Greater and Little Ararat behind, from the north: the classic
Armenian view; Little Ararat's clean cone at the left, the long saddle, Greater Ararat's broad ice dome right of
centre with a long east ridge falling to the right), ref-3 (late-summer silhouette, warm brown-violet rock, Little
Ararat bare), ref-2/ref-4 (the summer snow: a cap on the top third with a lace of gully fingers);
_culture/notes.md (Khor Virap's stone church with its drum and conical dome inside fortified walls with round
towers, the Ararat plain with vineyards, apricot orchards and poplar rows, storks, the doves released at Khor Virap).
Season: early summer (the climbing season opens in late June): an ice cap on the upper third with gully fingers,
Little Ararat bare. Poster licence: the relief is drawn about 2.2x the true vertical angle so the dome is the hero.
Moving elements are separate groups: motion-clouds, motion-birds, motion-car, motion-lights, motion-stars.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
from poster import Svg, path, smooth_path, stars, render_all, render_2x, cloud_mass
from s3marks import mopen, mclose
import galib

PAL = {
    "noon": dict(
        sky=[(0, "#1d3f93"), (0.55, "#3f7cc8"), (1, "#b9d4ea")],
        snow="#fbfaf5", snow_mid="#dfe6f2", snow_sh="#a9b6d8",
        rock_hi="#a8826c", rock="#8a6a62", rock_mid="#74585a", rock_sh="#5a4a5e", rib="#4c3e54",
        haze="#9c8ea8", haze2="#b4a9b8",
        plain_far="#a7ab7a", plain="#8f9a52", field=["#b9a85a", "#7d8c46", "#a89850", "#6f8040", "#cdb878"],
        poplar="#3e5a32", poplar_sh="#2c4228",
        hill="#b8955e", hill_sh="#8c6a48", hill_dk="#6a4e3c", ledge="#d2b27a",
        stone="#cf9f8a", stone_sh="#946a62", stone_dk="#6e5040", roof_c="#7e5e4a", slit="#3a2a26",
        soil="#c2985e", vine="#4f6e2e", vine2="#3c5826",
        house=["#e0cfae", "#c9b48e"], roof=["#9aa2a8", "#a8503a", "#5e7a6a"],
        sheep="#f2ecdc", sheep_sh="#cbbfa8", dark="#2a2224", skin="#b98a68",
        apricot="#5c7a34", apricot_sh="#3e5a2a", fruit="#e8902a", trunk="#5a4030",
        foot="#6e5a3e",
        cloud=("#ffffff", "#d3dcee"), bird="#f4f2ec", bird_dk="#1e1a1c", win=None, car="#c8c2b4",
        light="left"),
    "night": dict(
        sky=[(0, "#060a26"), (0.6, "#16205a"), (1, "#34407e")],
        snow="#dfe4fa", snow_mid="#aeb6e2", snow_sh="#7a82bc",
        rock_hi="#565686", rock="#3a3660", rock_mid="#2e2c54", rock_sh="#23224a", rib="#1c1c40",
        haze="#2a2c5a", haze2="#303466",
        plain_far="#1e2450", plain="#1a2048", field=["#20264e", "#181e44", "#1e2450", "#161c40", "#262c58"],
        poplar="#0e1230", poplar_sh="#0a0d26",
        hill="#3a3660", hill_sh="#2a2850", hill_dk="#1c1c3e", ledge="#4a4670",
        stone="#7a7096", stone_sh="#4e4670", stone_dk="#3a3050", roof_c="#5a4048", slit="#ffd27a",
        soil="#24244a", vine="#141838", vine2="#10132e",
        house=["#3a3a62", "#2c2c52"], roof=["#22264a", "#2a2040", "#1e2a40"],
        sheep="#6a6c98", sheep_sh="#4a4c7a", dark="#0c0c20", skin="#4a4060",
        apricot="#141a3a", apricot_sh="#0e1230", fruit="#2a2a50", trunk="#121430",
        foot="#1a1a3a",
        cloud=("#4a5290", "#2a3068"), bird="#8a90c0", bird_dk="#0c0c20", win="#ffcf6a", car="#2a2c50",
        light="right"),
    "dusk": dict(
        sky=[(0, "#26306e"), (0.45, "#6a5a9e"), (0.8, "#e09a96"), (1, "#f6c896")],
        snow="#ffe0c8", snow_mid="#f4c0b0", snow_sh="#b496c4",
        rock_hi="#d08a6c", rock="#b0705e", rock_mid="#8e5a5a", rock_sh="#6a4a62", rib="#563c58",
        haze="#8a6a8e", haze2="#a8849e",
        plain_far="#9a7a6e", plain="#7a6a52", field=["#a8804e", "#6e6a42", "#98724a", "#62603e", "#b8905e"],
        poplar="#3a3a3a", poplar_sh="#2a2a30",
        hill="#b07850", hill_sh="#7e5444", hill_dk="#5a3c3c", ledge="#d8a070",
        stone="#c88a60", stone_sh="#7e5650", stone_dk="#5a3c44", roof_c="#704a48", slit="#ffd27a",
        soil="#a87650", vine="#4a5a2e", vine2="#384624",
        house=["#e0b898", "#b89480"], roof=["#8a8898", "#a04a3a", "#56706a"],
        sheep="#f4dcc8", sheep_sh="#c4a498", dark="#2a1e24", skin="#a87060",
        apricot="#4a5a30", apricot_sh="#36442a", fruit="#e0802a", trunk="#4a3030",
        foot="#5a3c3a",
        cloud=("#ffd8c0", "#b48ab0"), bird="#ffe8d8", bird_dk="#2a1e24", win="#ffd27a", car="#b0a090",
        light="right"),
}

HORIZON = 600


def GY(y):
    """Greater Ararat's relief raised 1.19x about the plain (the dome is the hero)."""
    return 600 - (600 - y) * 1.19


def LY(y):
    return 600 - (600 - y) * 0.93


SUMMIT = (1040, GY(231))


def catmull(ctrl, step=4):
    """Dense polyline through control points (Catmull-Rom), for skyline sampling."""
    P = [ctrl[0]] + ctrl + [ctrl[-1]]
    out = []
    for k in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[k - 1], P[k], P[k + 1], P[k + 2]
        n = max(2, int(abs(p2[0] - p1[0]) / step))
        for i in range(n):
            t = i / n
            t2, t3 = t * t, t * t * t
            x = 0.5 * (2 * p1[0] + (-p0[0] + p2[0]) * t + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * (2 * p1[1] + (-p0[1] + p2[1]) * t + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
    out.append(ctrl[-1])
    return out


# skyline traced from ref-6 (x scaled 1.6 about Greater Ararat's summit, relief ~2.2x): Little Ararat's cone at
# the left, the Sardar Bulak saddle, Greater Ararat's west shoulder, the broad summit dome, the long east ridge with
# its shoulder (Kip Gol) and the fall to the plain at the right edge
LITTLE = [(-30, 596), (120, 590), (250, 560), (340, 480), (410, 380), (452, 318), (472, 302), (492, 318),
          (540, 380), (600, 438), (660, 466), (720, 470)]
GREATER = [(560, 524), (660, 482), (720, 456), (790, 416), (850, 368), (900, 318), (945, 278), (985, 250), (1012, 236),
           (1040, 231), (1072, 233), (1110, 240), (1170, 256), (1232, 270), (1290, 278), (1330, 292), (1400, 320),
           (1470, 352), (1540, 388), (1640, 436)]  # c3: the west shoulder bulges (a broad dome, not a leaning apex)
# the dome is the hero: relief raised 1.2x about the plain (summit at y ~150)
GREATER = [(x, 600 - (600 - y) * 1.19) for x, y in GREATER]
LITTLE = [(x, 600 - (600 - y) * 0.93) for x, y in LITTLE]


def sky_y(pts, x):
    best = None
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        if x0 <= x <= x1 and x1 > x0:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return best if best is not None else 2000


def build(mode, W, H):
    c = PAL[mode]
    s = Svg(W, H)
    rng = random.Random(7)
    lit_left = c["light"] == "left"
    s.rect(0, 0, W, H, s.vgrad(c["sky"], 0, 640))

    # ---------------------------------------------------------------- sky
    if mode == "night":
        moon = (1400, 150)
        mopen(s, "stars", "stars")
        stars(s, random.Random(31), 300, 520, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 80
              or (x > 600 and y > sky_y(GREATER_D, x) - 8))
        mclose(s)
        galib.glow(s, *moon, 130, "#c9c3ef", 0.32)
        s.circle(*moon, 40, "#fbf3d6")
    elif mode == "noon":
        mopen(s, "clouds", "clouds")
        cloud_mass(s, 1390, 176, 190, 46, 11, *c["cloud"], light=-1)
        mclose(s)
    else:
        galib.glow(s, 1560, 470, 260, "#ffe2b0", 0.45)
        mopen(s, "clouds", "clouds")
        cloud_mass(s, 1330, 160, 220, 30, 3, *c["cloud"], light=1)
        mclose(s)

    # ---------------------------------------------------------------- Little Ararat (bare cone)
    lp = LITTLE_D
    ld = path(lp + [(760, 640), (-30, 640)])
    s.p(ld, c["rock"])
    lc = s.clip(ld)
    s.add(f'<g clip-path="url(#{lc})">')
    # shaded flank (away from the light), cut on a zigzag terminator down the cone
    apex = (472, LY(302))
    if lit_left:
        term = [(apex[0], apex[1] - 2), (478, LY(340)), (474, LY(380)), (486, LY(420)), (482, LY(470)), (498, LY(520)), (494, 640)]
        s.p(path(term + [(800, 640), (800, 200)]), c["rock_sh"])
    else:
        term = [(apex[0], apex[1] - 2), (466, LY(340)), (470, LY(380)), (458, LY(420)), (462, LY(470)), (446, LY(520)), (450, 640)]
        s.p(path(term + [(-40, 640), (-40, 200)]), c["rock_sh"])
    # radial erosion gullies on the cone (narrow at the top, widening to a blunt foot)
    for k, ang in enumerate([-0.62, -0.38, -0.16, 0.12, 0.34, 0.58]):
        tx, ty = apex[0] + math.sin(ang) * 30, apex[1] + 34
        bx, by = apex[0] + math.sin(ang) * 230, apex[1] + 230
        w0, w1 = 1.5, 9 + (k % 3) * 3
        s.p(path([(tx - w0, ty), (tx + w0, ty), (bx + w1, by), (bx - w1 * 0.6, by + 8)]), c["rib"],
            'fill-opacity="0.55"')
    s.add("</g>")

    # ---------------------------------------------------------------- Greater Ararat
    gp = GREATER_D
    md = path(gp + [(1640, 660), (700, 660)])  # c-10: the west foot slants down behind Little Ararat (no vertical step)
    s.p(md, c["rock"])
    mc = s.clip(md)
    ribs = [(960, 330, 948, 470, 14), (1150, 320, 1176, 450, 18), (1290, 330, 1318, 480, 15),
            (1420, 370, 1446, 470, 14), (1066, 320, 1074, 440, 12)]
    ribs = [(x0, GY(y0), x1, GY(y1), w) for (x0, y0, x1, y1, w) in ribs]  # c-6: gullies continue below the tongues, then end

    def rib_d(r):
        x0, y0, x1, y1, w = r
        return path([(x0 - 2, y0), (x0 + 2, y0), (x1 + w * 0.6, y1 - 6), (x1 + w * 0.15, y1), (x1 - w * 0.5, y1 - 4)])

    # summer ice cap draped over the dome: deepest under the summit, thinning along both ridges, its lower edge a
    # lace of blunt gully fingers (angular trapezoids, >= 30 px of rock between)
    def depth(x):
        d = x - SUMMIT[0]
        k = 200.0 if d < 0 else 330.0  # the west ridge sheds its snow sooner (steeper, sunlit)
        base = max(0.0, 196 * math.exp(-(abs(d) / k) ** 1.6) - 12)  # c3: the cap reaches about halfway down
        # lace: blunt tongues in the gullies (flat-bottomed bumps >= 30 px apart), only where the cap is deep
        lace = 0.0
        if base > 40:
            for (tc, tw, tl) in TONGUES:
                u = abs(x - tc) / (tw / 2)
                if u < 1:
                    lace = max(lace, tl * min(1.0, (1 - u) / 0.45) * min(1.0, (base - 40) / 50))
        return max(0.0, base + lace + 5 * math.sin(x / 13.0) * min(1.0, base / 30.0))
    edge = []
    xs = list(range(560, 1600, 4))
    for x in xs:
        dd = depth(x)
        if dd > 1.5:
            edge.append((x, sky_y(gp, x) + dd))
    snow_d = path(edge + [(x, sky_y(gp, x) - 4) for x in xs[::-1] if depth(x) > 1.5])
    fd = []
    snow_all = snow_d + " " + " ".join(fd)
    haze_d = "M0,0 Z"

    def hi_d():
        """c-6: one paler lit plane along the lit ridge (the dome turns toward the light; adds the lit rock step)."""
        xr = list(range(566, int(SUMMIT[0]) - 40, 6)) if lit_left else list(range(int(SUMMIT[0]) + 150, 1612, 6))
        top = [(x, sky_y(gp, x) - 4) for x in xr]
        far = (lambda x: (xr[-1] - x) / (xr[-1] - xr[0])) if lit_left else (lambda x: (x - xr[0]) / (xr[-1] - xr[0]))
        # thin at the summit end, widening down the ridge until its foot runs into the plain (no lens edge)
        edge_fade = (lambda x: min(1.0, max(0.0, (x - 566) / 110.0))) if lit_left else (lambda x: 1.0)
        bot = [(x, sky_y(gp, x) + 6 + 130 * far(x) ** 1.3 * edge_fade(x)) for x in xr[::-1]]
        return path(top + bot)

    def face(rock, rib, snow, hi=None):
        s.p(md, c[rock])
        if hi:
            s.p(hi_d(), c[hi])
        for r in ribs[:0]:  # c3: no dark vertical slashes on the face (the lit/shade planes carry it)
            s.p(rib_d(r), c[rib])
        s.p(snow_all, c[snow])
        s.p(haze_d, c["haze"]) if False else None

    s.add(f'<g clip-path="url(#{mc})">')
    face("rock", "rock_mid", "snow", hi="rock_hi")
    s.add("</g>")
    # the shaded side (away from the light) drawn again in shade inks, clipped to the face; a mid facet on the
    # broad shoulder toward the light so the dome turns in three planes
    SX, SY = SUMMIT
    if lit_left:
        term = [(SX + 6, SY - 4), (SX + 16, SY + 40), (SX + 10, SY + 84), (SX + 34, SY + 130), (SX + 30, SY + 180),
                (SX + 62, SY + 240), (SX + 58, SY + 300), (SX + 110, SY + 360), (SX + 220, 700)]
        shade = path(term + [(1700, 700), (1700, 100)])
        mid = path([(SX - 20, SY + 6), (SX - 54, SY + 60), (SX - 80, SY + 150), (SX - 110, SY + 260),
                    (SX - 100, SY + 400), (SX - 60, SY + 400), (SX - 50, SY + 260), (SX - 34, SY + 150), (SX - 22, SY + 60)])
    else:
        term = [(SX - 6, SY - 4), (SX - 16, SY + 40), (SX - 10, SY + 84), (SX - 34, SY + 130), (SX - 30, SY + 180),
                (SX - 62, SY + 240), (SX - 58, SY + 300), (SX - 110, SY + 360), (SX - 220, 700)]
        shade = path(term + [(500, 700), (500, 100)])
        mid = path([(SX + 20, SY + 6), (SX + 60, SY + 50), (SX + 110, SY + 120), (SX + 150, SY + 260),
                    (SX + 150, SY + 400), (SX + 100, SY + 400), (SX + 90, SY + 260), (SX + 60, SY + 140), (SX + 26, SY + 60)])
    for fill_d, inks in [(shade, ("rock_sh", "rib", "snow_sh"))]:  # c-6: the mid facet read as a pillar
        cid = s.clip(fill_d)
        s.add(f'<g clip-path="url(#{mc})"><g clip-path="url(#{cid})">')
        face(*inks)
        s.add("</g></g>")
    # (no haze veil at the foot: a flat violet strip read as a ruled band; the poplar rows meet the rock instead)
    if mode == "night":
        mopen(s, "lights", "lights")
        for (hx, hy) in [(SX - 30, SY + 92), (SX - 36, SY + 120)]:  # headlamps of a summit party above high camp
            s.circle(hx, hy, 1.8, "#fff2c0")
        mclose(s)

    # ---------------------------------------------------------------- the Ararat plain
    s.rect(-30, HORIZON, 1700, 460, c["plain_far"])
    fr = random.Random(12)
    # field strips in perspective (wider toward the viewer), irrigated greens and summer golds
    y = HORIZON + 4
    row = 0
    while y < 760:
        h = 9 + (y - HORIZON) * 0.3
        x = -30 - fr.uniform(0, 80)
        while x < 1650:
            w = fr.uniform(220, 480) * (1 + (y - HORIZON) / 120)
            s.rect(x, y, w - 2, h, c["field"][(row + int(x / 97)) % 5])
            x += w
        y += h  # (a 1.2-unit gap between strips read as 1-px hairlines)
        row += 1
    # poplar rows along the irrigation ditches, and village clusters with tin roofs among orchards
    def poplar(x, yb, h):
        w = max(2.6, h * 0.16)
        d = smooth_path([(x, yb - h), (x + w * 0.5, yb - h * 0.55), (x + w * 0.45, yb), (x - w * 0.45, yb),
                         (x - w * 0.5, yb - h * 0.55)])
        s.p(d, c["poplar"])
        sd = smooth_path([(x, yb - h), (x + w * 0.5, yb - h * 0.55), (x + w * 0.45, yb), (x + w * 0.05, yb),
                          (x + w * 0.1, yb - h * 0.6)]) if lit_left else smooth_path(
            [(x, yb - h), (x - w * 0.5, yb - h * 0.55), (x - w * 0.45, yb), (x - w * 0.05, yb), (x - w * 0.1, yb - h * 0.6)])
        s.p(sd, c["poplar_sh"])

    def village(cx, yb, n, sc, seed):
        g = random.Random(seed)
        # orchard behind
        for k in range(n + 3):
            ox = cx + g.uniform(-n * 9 * sc, n * 9 * sc)
            s.p(smooth_path([(ox - 9 * sc, yb - 1), (ox - 7 * sc, yb - 8 * sc), (ox, yb - 11 * sc),
                             (ox + 8 * sc, yb - 7 * sc), (ox + 9 * sc, yb - 1)]), c["apricot_sh"])
        hs = []
        for k in range(n):
            hx = cx + (k - n / 2) * 13 * sc + g.uniform(-3, 3) * sc
            hy = yb + g.uniform(-2, 3) * sc
            hs.append((hy, hx))
        for hy, hx in sorted(hs):
            w, h = g.uniform(10, 15) * sc, g.uniform(6, 8) * sc
            s.rect(hx, hy - h, w, h, c["house"][0])
            sh_x = hx + w * 0.62 if lit_left else hx
            s.rect(sh_x, hy - h, w * 0.38, h, c["house"][1])
            # low hipped tin roof
            s.p(path([(hx - 1.5 * sc, hy - h), (hx + w + 1.5 * sc, hy - h), (hx + w * 0.75, hy - h - 4 * sc),
                      (hx + w * 0.25, hy - h - 4 * sc)]), c["roof"][g.randrange(3)])
            if c["win"] and g.random() < 0.72:
                s.rect(hx + w * 0.22, hy - h * 0.62, max(1.6, 1.8 * sc), max(1.6, 2 * sc), c["win"])
        for k in range(max(2, n // 2)):
            poplar(cx + g.uniform(-n * 8 * sc, n * 8 * sc), yb - g.uniform(1, 4) * sc, g.uniform(22, 34) * sc)

    for (yb, x0, x1, gap, hk) in [(612, 0, 1600, 72, 0.09), (640, 700, 1600, 54, 0.12), (672, 760, 1600, 50, 0.16)]:
        x = x0 + fr.uniform(0, gap)
        while x < x1:
            if fr.random() < 0.8:
                poplar(x, yb, (yb - HORIZON + 30) * hk * fr.uniform(0.85, 1.1) * 2.2)
            x += gap * fr.uniform(0.7, 1.3)
    village(860, 618, 6, 0.8, 1)
    village(1300, 626, 8, 0.95, 2)
    village(1520, 652, 5, 1.2, 3)
    # the road across the plain with a car (moving)
    s.p(path([(700, 690), (1650, 662), (1650, 668), (700, 697)]), c["hill_sh"] if mode != "night" else c["plain"])
    mopen(s, "car", "trains")
    cx_, cy_ = 1180, 676
    s.p(path([(cx_ - 12, cy_), (cx_ + 12, cy_), (cx_ + 11, cy_ - 5), (cx_ + 5, cy_ - 6), (cx_ + 2, cy_ - 10),
              (cx_ - 8, cy_ - 10), (cx_ - 11, cy_ - 5)]), c["car"])
    if mode == "night":
        s.p(path([(cx_ + 12, cy_ - 4), (cx_ + 60, cy_ - 9), (cx_ + 60, cy_ + 2), (cx_ + 12, cy_ - 1)]), "#ffe8a8",
            'fill-opacity="0.35"')
    mclose(s)

    # ---------------------------------------------------------------- vineyard (right foreground)
    field = path([(760, 700), (1650, 680), (1650, 1030), (900, 1030)])
    s.p(field, c["soil"])
    vc = s.clip(field)
    s.add(f'<g clip-path="url(#{vc})">')
    vp = (1320, 610)
    # c3 (audit + style review: converging striped rows out-shouted the hero): a few field patches of different
    # crops split along lines toward the vanishing point -- golden wheat stubble, ONE vineyard with a few low-contrast
    # rows, green alfalfa -- each a flat plane
    def ray(a):
        return vp[0] + math.tan(a) * 600

    s.p(path([vp, (ray(-1.3), 1210), (ray(-0.62), 1210)]), galib.mix(c["field"][1], c["soil"], 0.3))
    s.p(path([vp, (ray(0.34), 1210), (ray(1.3), 1210)]), galib.mix(c["vine"], c["soil"], 0.35))
    vine_soft, vine_soft2 = galib.mix(c["vine"], c["soil"], 0.5), galib.mix(c["vine2"], c["soil"], 0.35)
    for k in range(-2, 2):
        a0 = k * 0.2 - 0.12
        s.p(path([vp, (ray(a0), vp[1] + 600), (ray(a0 + 0.09), vp[1] + 600)]), vine_soft)
        s.p(path([vp, (ray(a0 + (0.09 if lit_left else 0.0)), vp[1] + 600),
                  (ray(a0 + (0.06 if lit_left else 0.03)), vp[1] + 600)]), vine_soft2)
    s.p(smooth_path([(700, 948), (1000, 936), (1300, 944), (1660, 932)], close=False) + " L1660,1040 L700,1040 Z",
        c["foot"])
    s.add("</g>")
    # apricot tree at the vineyard's edge (fruit as warm dashes), grounded with a shadow
    tx, ty = 1490, 862
    s.p(smooth_path([(tx - 70, ty + 4), (tx, ty - 4), (tx + 80, ty + 4), (tx, ty + 10)]), c["vine2"])
    s.p(path([(tx - 6, ty), (tx + 6, ty), (tx + 4, ty - 70), (tx + 26, ty - 120), (tx + 20, ty - 122),
              (tx - 1, ty - 84), (tx - 20, ty - 118), (tx - 26, ty - 114), (tx - 5, ty - 70)]), c["trunk"])
    crown = [(tx - 96, ty - 110), (tx - 80, ty - 160), (tx - 30, ty - 196), (tx + 30, ty - 200), (tx + 86, ty - 168),
             (tx + 104, ty - 118), (tx + 60, ty - 90), (tx - 50, ty - 88)]
    s.p(smooth_path(crown), c["apricot"])
    sh = [(tx + 10, ty - 196), (tx + 86, ty - 168), (tx + 104, ty - 118), (tx + 60, ty - 90), (tx + 8, ty - 92),
          (tx + 30, ty - 130)] if lit_left else [(tx - 10, ty - 196), (tx - 80, ty - 160), (tx - 96, ty - 110),
                                                    (tx - 50, ty - 88), (tx - 8, ty - 92), (tx - 30, ty - 130)]
    s.p(smooth_path(sh), c["apricot_sh"])
    if mode != "night":
        g = random.Random(5)
        for k in range(26):
            fx, fy = tx + g.uniform(-80, 80), ty - g.uniform(100, 180)
            if ((fx - tx) / 95) ** 2 + ((fy - ty + 140) / 55) ** 2 < 1:
                s.circle(fx, fy, 3.2, c["fruit"])

    # ---------------------------------------------------------------- Khor Virap on its rock hill (left)
    hill = smooth_path([(-40, 700), (120, 672), (300, 664), (560, 664), (720, 676), (820, 720), (900, 800),
                        (980, 900), (1040, 1040), (-40, 1040)])
    s.p(hill, c["hill"])
    hc = s.clip(hill)
    s.add(f'<g clip-path="url(#{hc})">')
    # rock structure: the volcanic outcrops of Khor Virap's hill as angular blocks (lit top, lit face toward the
    # light, shaded face, grounded on a dark seam), with dry-grass tufts and a few thorn shrubs between
    g = random.Random(21)
    blocks = [(700, 770, 60), (560, 850, 150), (840, 860, 70), (330, 810, 110), (90, 790, 130), (180, 935, 210)]
    # shaded hollows first: broad swales that model the hill's form
    for (hx0, hy0, hw0) in []:
        s.p(smooth_path([(hx0 - hw0 / 2, hy0), (hx0 - hw0 / 4, hy0 - 14), (hx0 + hw0 / 3, hy0 - 10),
                         (hx0 + hw0 / 2, hy0 + 2), (hx0 + hw0 / 4, hy0 + 18), (hx0 - hw0 / 3, hy0 + 14)]),
            c["hill_sh"] if mode != "night" else c["hill_dk"], 'fill-opacity="0.45"')
    for kb, (bx, by, bw) in enumerate(blocks):
        # c-8: each outcrop a cluster of 2-3 varied stones (slab, block, lump: galib.boulder) on one ground shadow,
        # instead of one repeated wedge
        s.p(path([(bx - bw * 0.6, by + 2), (bx + bw * 0.7, by + 2), (bx + bw * 0.6, by + 8), (bx - bw * 0.5, by + 7)]),
            c["hill_sh"])
        for j, (ox, sc) in enumerate([(-0.22, 0.30), (0.2, 0.22), (0.02, 0.16)][: 2 + kb % 2]):
            galib.boulder(s, bx + ox * bw, by + 2, bw * sc, c["ledge"], c["hill_sh"], seed=kb * 7 + j,
                          light=-1 if lit_left else 1)
    # c-9: thorn cushions (Astragalus/Acantholimon, the notes' steppe plants) instead of repeated twin-spike tufts:
    # low rounded mounds, sage lit top over a shaded underside, larger toward the viewer, in loose groups
    cush = {"noon": ("#9aa266", "#66703e"), "night": (c["hill_sh"], c["hill_dk"]), "dusk": ("#a08a58", "#6a5a3e")}[mode]
    for k in range(30):
        tx_, ty_ = g.uniform(-20, 900), g.uniform(720, 1000)
        if ty_ < 700 + 0.25 * max(0, tx_ - 700):
            continue
        sz = (5 + (ty_ - 700) * 0.05) * g.uniform(0.7, 1.3)
        s.p(f"M{tx_ - sz * 1.5:.1f},{ty_:.1f} C{tx_ - sz * 1.4:.1f},{ty_ - sz * 1.3:.1f} {tx_ + sz * 1.4:.1f},"
            f"{ty_ - sz * 1.3:.1f} {tx_ + sz * 1.5:.1f},{ty_:.1f} Z", cush[1])
        dm = (f"M{tx_ - sz * 1.5:.1f},{ty_:.1f} C{tx_ - sz * 1.4:.1f},{ty_ - sz * 1.3:.1f} {tx_ + sz * 1.4:.1f},"
              f"{ty_ - sz * 1.3:.1f} {tx_ + sz * 1.5:.1f},{ty_:.1f} Z")
        cid_ = s.clip(dm)
        lx = -0.45 if lit_left else 0.45
        # the lit top: a larger lens offset toward the light and clipped to the mound (no 1-px shade rim on top)
        s.add(f'<g clip-path="url(#{cid_})">')
        s.p(f"M{tx_ - sz * 2 + lx * sz:.1f},{ty_ - sz * 0.55:.1f} Q{tx_ + lx * sz:.1f},{ty_ - sz * 0.9:.1f} "
            f"{tx_ + sz * 2 + lx * sz:.1f},{ty_ - sz * 0.6:.1f} L{tx_ + sz * 2 + lx * sz:.1f},{ty_ - sz * 3:.1f} "
            f"L{tx_ - sz * 2 + lx * sz:.1f},{ty_ - sz * 3:.1f} Z", cush[0])
        s.add("</g>")
    # the calm foot: a broad shaded slope at the bottom
    s.p(smooth_path([(-40, 952), (300, 940), (700, 950), (1000, 946), (1300, 944)], close=False) + " L1300,1040 L-40,1040 Z",
        c["foot"])
    s.add("</g>")

    # the monastery: fortified walls with round towers, the church of Surb Astvatsatsin (drum and conical dome),
    # the small chapel of St Gregory; stone lit from the scene's light, slits and arched doors
    def wall_seg(x0, x1, yb, h):
        s.rect(x0, yb - h, x1 - x0, h, c["stone"])
        for k in range(int((x1 - x0) / 30)):  # c3: fewer, broader merlons (the notch comb was a row of specks)
            s.rect(x0 + 6 + k * 30, yb - h - 6, 14, 6, c["stone"])
        # c3: the wall turns away from the light at its far end (a shaded return plane), shade along its foot
        rw = (x1 - x0) * 0.16
        rx = x1 - rw if lit_left else x0
        s.rect(rx, yb - h - 6, rw, h + 6, c["stone_sh"])
        s.rect(x0, yb - 6, x1 - x0, 6, c["stone_sh"])

    def tower(x, yb, r, h):
        s.rect(x - r, yb - h, 2 * r, h, c["stone"])
        sx = x + r * 0.2 if lit_left else x - r
        s.rect(sx, yb - h, r * 0.8, h, c["stone_sh"])
        s.p(path([(x - r - 2, yb - h), (x + r + 2, yb - h), (x + r * 0.2, yb - h - r * 0.9), (x - r * 0.2, yb - h - r * 0.9)]),
            c["roof_c"])
        s.rect(x - 1.5, yb - h * 0.6, 3, 8, c["slit"])

    yb = 690
    if c["win"]:
        pass  # c3: no floodlight disc over the monastery (audit: orange mass + halo); only windows and the gate are lit
    wall_seg(240, 760, yb, 44)
    # the church: nave and transepts with gables, an octagonal drum and the conical dome; cross on top
    cx0 = 520
    body = (cx0 - 56, yb - 44 - 54, 112, 54)
    s.rect(*body, c["stone"])
    sx = cx0 + 6 if lit_left else cx0 - 56
    s.rect(sx, body[1], 50, 54, c["stone_sh"])
    s.p(path([(cx0 - 60, body[1]), (cx0 + 60, body[1]), (cx0 + 30, body[1] - 22), (cx0 - 30, body[1] - 22)]),
        c["roof_c"])
    s.p(path([(cx0 - 22, body[1] - 18), (cx0, body[1] - 34), (cx0 + 22, body[1] - 18)]), c["stone"])  # gable
    dy0 = body[1] - 30
    s.rect(cx0 - 20, dy0 - 40, 40, 40, c["stone"])
    sxd = cx0 + 3 if lit_left else cx0 - 20
    s.rect(sxd, dy0 - 40, 17, 40, c["stone_sh"])
    for k in (-12, 0, 12):  # drum windows
        s.rect(cx0 + k - 2, dy0 - 32, 4, 12, c["slit"])
    s.p(path([(cx0 - 25, dy0 - 40), (cx0 + 25, dy0 - 40), (cx0, dy0 - 82)]), c["roof_c"])
    s.p(path([(cx0 if lit_left else cx0 - 25, dy0 - 82 if lit_left else dy0 - 40), (cx0 + 25, dy0 - 40),
              (cx0, dy0 - 40)]) if lit_left else path([(cx0, dy0 - 82), (cx0 - 25, dy0 - 40), (cx0, dy0 - 40)]),
        c["stone_dk"])
    s.rect(cx0 - 1.2, dy0 - 100, 2.4, 20, c["dark"])
    s.rect(cx0 - 7, dy0 - 94, 14, 2.4, c["dark"])
    for k in (-34, 34):  # arched windows on the nave
        s.p(f"M{cx0 + k - 3},{body[1] + 30} v-12 a3,3 0 0 1 6,0 v12 Z", c["slit"])
    # St Gregory's chapel at the right corner of the court: smaller cone
    gx = 690
    s.rect(gx - 18, yb - 44 - 26, 36, 26, c["stone"])
    s.rect(gx - 9, yb - 44 - 46, 18, 20, c["stone"])
    s.rect(gx + (0 if lit_left else -9), yb - 44 - 46, 9, 46, c["stone_sh"])
    s.p(path([(gx - 12, yb - 90), (gx + 12, yb - 90), (gx, yb - 112)]), c["roof_c"])
    s.rect(gx - 0.8, yb - 124, 1.6, 12, c["dark"])
    s.rect(gx - 4, yb - 120, 8, 1.6, c["dark"])
    # the walls in front of the church, with round towers at the corners and the gate
    wall_seg(250, 750, yb + 22, 36)
    tower(250, yb + 24, 18, 62)
    tower(470, yb + 22, 14, 52)
    tower(752, yb + 22, 16, 58)
    s.p(f"M590,{yb + 22} v-20 a10,10 0 0 1 20,0 v20 Z", c["slit"] if c["win"] else c["stone_dk"])
    # the path up to the gate, with visitors (pilgrims) and a cypress-like poplar pair
    s.p(path([(600, yb + 22), (612, yb + 22), (700, 800), (760, 900), (700, 900), (660, 800)]), c["ledge"])
    for (px, py, col) in [(664, 790, "#3c4c8a"), (690, 832, "#a8402e"), (700, 838, c["dark"])]:
        s.rect(px - 3, py - 16, 6, 12, col if mode != "night" else c["dark"])
        s.rect(px - 2.6, py - 4, 2, 6, c["dark"])
        s.rect(px + 0.6, py - 4, 2, 6, c["dark"])
        s.circle(px, py - 19, 3.2, c["skin"])
    poplar(214, 700, 130)
    poplar(196, 704, 104)
    # a flock of sheep on the hill's lower slope with their shepherd
    g = random.Random(9)
    for k in range(16):
        sx_, sy_ = 760 + g.uniform(-110, 110), 900 + g.uniform(-26, 26)
        sy_ += 0.3 * (sx_ - 760)
        s.p(smooth_path([(sx_ - 9, sy_), (sx_ - 8, sy_ - 8), (sx_, sy_ - 10), (sx_ + 8, sy_ - 8), (sx_ + 9, sy_)]),
            c["sheep"])
        s.p(path([(sx_ + 1, sy_), (sx_ + 9, sy_), (sx_ + 8, sy_ - 6)]), c["sheep_sh"])
        hx = sx_ - 11 if g.random() < 0.5 else sx_ + 11
        s.circle(hx, sy_ - 5, 2.8, c["dark"])
    shx, shy = 640, 902
    s.p(path([(shx - 7, shy), (shx - 4, shy - 30), (shx + 4, shy - 30), (shx + 7, shy)]), c["dark"])
    s.circle(shx, shy - 35, 4.2, c["skin"])
    s.add(f'<path d="M{shx + 9},{shy} L{shx + 13},{shy - 44} q2,-4 5,-1" stroke="{c["trunk"]}" stroke-width="2" fill="none"/>')

    # ---------------------------------------------------------------- birds (moving): white storks over the plain,
    # the doves released at Khor Virap above the church
    mopen(s, "birds", "birds")
    for (bx, by, sc) in ([(820, 520, 1.5), (880, 548, 1.1)] if mode != "night" else []):
        s.p(f"M{bx - 22 * sc},{by - 3 * sc} Q{bx - 10 * sc},{by - 6 * sc} {bx},{by} Q{bx + 10 * sc},{by - 6 * sc} "
            f"{bx + 22 * sc},{by - 4 * sc} Q{bx + 10 * sc},{by - 1 * sc} {bx},{by + 3 * sc} Q{bx - 10 * sc},{by - 1 * sc} "
            f"{bx - 22 * sc},{by - 3 * sc} Z", c["bird"])
        s.p(f"M{bx - 22 * sc},{by - 3 * sc} L{bx - 12 * sc},{by - 4.4 * sc} L{bx - 13 * sc},{by - 1.6 * sc} Z "
            f"M{bx + 22 * sc},{by - 4 * sc} L{bx + 12 * sc},{by - 4.6 * sc} L{bx + 13 * sc},{by - 1.8 * sc} Z", c["bird_dk"])
        s.p(f"M{bx + 2 * sc},{by + 1 * sc} L{bx + 14 * sc},{by + 1.5 * sc} L{bx + 2 * sc},{by + 2.6 * sc} Z",
            "#d8402a" if mode == "noon" else c["bird_dk"])
    if mode != "night":
        for (bx, by) in [(560, 470), (590, 456), (606, 480), (540, 450)]:
            s.p(f"M{bx - 7},{by} Q{bx - 3},{by - 4} {bx},{by} Q{bx + 3},{by - 4} {bx + 7},{by} Q{bx},{by + 2.4} {bx - 7},{by} Z",
                c["bird"])
    mclose(s)
    return s.text()


LITTLE_D = catmull(LITTLE)
GREATER_D = catmull(GREATER)
_tr = random.Random(8)
TONGUES = []
_x = 820.0
while _x < 1500:
    TONGUES.append((_x, _tr.uniform(64, 110), _tr.uniform(16, 38)))  # c3: few broad blunt tongues (no icicles)
    _x += _tr.uniform(120, 180)

PEAK_ID = "ararat"

if __name__ == "__main__":
    if "GA_OUT" not in os.environ:
        sys.exit("export GA_OUT=<night>/renders/golden-age first")
    os.makedirs("/Users/fmava/.hermes/cache/scratch/summit-night/F-golden-age", exist_ok=True)
    galib.render_set(build, "ararat", hours=("noon", "night"), wall_mode="dusk", layers=True)
