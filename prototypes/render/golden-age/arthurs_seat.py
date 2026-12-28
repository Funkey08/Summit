"""Arthur's Seat from Regent Road (Calton Hill), Edinburgh, as a golden-age travel poster (night 2026-12-28, slot 3).

Run: export GA_OUT=<night>/renders/golden-age; nice uv run --with numpy --with pillow --with skia-python python arthurs_seat.py
References: references/arthurs-seat/ref-1 (the view from Calton Hill: Whinny Hill at the left, the Lion's Head
summit knob, the long near-level top of Salisbury Crags ending in its prow at the right, Holyrood Palace, Dynamic
Earth's white tent roof, the Canongate tenements), notes.md (sandstone tenements of 4-6 storeys with slate roofs and
chimney stacks, the Regent Road parapet, Burns Monument, sycamore, gorse, gulls); _culture/notes.md (Holyrood
Palace, Old Town tenements, Burns Monument rotunda, Saltire, gorse yellow, sandstone grey-gold, slate).
Season: late May (gorse in flower). Skyline traced from ref-1 (x 1.75, y 3.0 about the summit: the hill is the hero).
Cycle 2 (lead review: "not recognisable"): galib palette ramps; the Lion's Head as a knuckled dark basalt crown with
the Haunch and ridge outcrops on a darker heath cone; Salisbury Crags as a cliff growing out of its slope to the prow,
seated on a scree apron with the Radical Road below; gorse as few big ragged masses seated on the slope; the Old Town
grown on three tiers (varied heights, crow-stepped gables, chimney stacks, a spire, closes with trees).
Moving elements are separate groups: clouds, birds, flags, lights, stars, people.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
from poster import Svg, path, smooth_path, stars, render_all, render_2x, cloud_mass, blob
from s3marks import mopen, mclose
import galib
from ararat import catmull, sky_y

# Edinburgh's own inks on galib's ramps: sandstone grey-gold, dark basalt, gorse gold, heath on the summit cone
_DAY_OVER = dict(
    stone=galib.ramp_from("#b8a27a", spread=0.5),
    rock=galib.ramp_from("#5e5254", spread=0.55),
    hill=galib.ramp_from("#6e7448", spread=0.5),
    meadow=["#a8b85e", "#8ea24e", "#74883e", "#56683a"],
)


def PAL(mode):
    if mode == "night":
        P = galib.palette("night", **{k: v for k, v in galib.night_of(_DAY_OVER).items() if k in ("stone",)})
    elif mode == "noon":
        P = galib.palette("noon", **_DAY_OVER)
    else:
        P = galib.palette(mode, stone=[galib.mix(c, "#ff9a5a", 0.15) for c in _DAY_OVER["stone"]],
                          rock=[galib.mix(c, "#7a3a5a", 0.25) for c in _DAY_OVER["rock"]])
    night = mode == "night"
    sk = P["sky"]
    c = dict(
        sky=[(i / (len(sk) - 1), col) for i, col in enumerate(sk)],
        grass=P.ink("meadow", 1), grass_mid=P.ink("meadow", 2), grass_sh=P.ink("meadow", 3),
        heath=P.ink("hill", 1), heath_sh=P.ink("hill", 2),
        rock=P.ink("rock", 2), rock_lit=P.ink("rock", 1), rock_sh=P.ink("rock", 3), rock_top=P.ink("rock", 0),
        scree=galib.mix(P.ink("stone", 2), P.ink("rock", 1), 0.45), road=P["trail"] if not night else P.ink("stone", 1),
        gorse=P["flag_yellow"] if not night else P.ink("thatch", 1), gorse_sh=P.ink("thatch", 1),
        gorse_bush=P.ink("conifer", 1), gorse_deep=P.ink("conifer", 2),
        stone=P.ink("stone", 1), stone_mid=galib.mix(P.ink("stone", 1), P.ink("stone", 2), 0.4), stone_sh=P.ink("stone", 2), stone_dk=P.ink("stone", 3),
        slate=P.ink("slate", 1), slate_lit=P.ink("slate", 0), slate_sh=P.ink("slate", 2),
        chimney=P.ink("stone", 2), win=P.deep("wall") if night else P["win"], lit=P["win"] if night else None,
        white=P.ink("wall", 0), white_sh=P.ink("wall", 2),
        tree=P.ink("broadleaf", 2), tree_sh=P.ink("broadleaf", 3), tree2=P.ink("broadleaf", 1),
        trunk=P.ink("wood", 3),
        parapet=P.ink("stone", 1), parapet_sh=P.ink("stone", 2), rail=P.deep("rock"), setts=galib.mix(P.ink("stone", 2), P.ink("slate", 2), 0.5),
        mon=P.ink("wall", 0), mon_sh=P.ink("wall", 2),
        cloud=(P.ink("cloud", 0), P.ink("cloud", 2)), gull=P.ink("cloud", 0), gull_dk=P["bird"],
        flag=(P["flag_blue"], P["flag_white"]),
        person=[P["flag_blue"], P["hiker"], P.ink("conifer", 1)], skin=P.ink("wall", 1) if not night else P.ink("wall", 2),
        moon=P["moon"], light="right" if mode in ("night", "dusk") else "left")
    c["P"] = P
    return c


def R(x, y):
    """ref-1 pixel -> poster frame (summit at 1000,170)."""
    return ((x - 540) * 1.75 + 1000, (y - 62) * 3.0 + 170)


# the whole hill's skyline traced from ref-1: Whinny Hill, Hunter's Bog saddle, the Lion's Head, the Haunch
HILL = [R(x, y) for x, y in [(-90, 146), (-20, 132), (60, 118), (140, 104), (220, 96), (300, 95), (360, 99), (400, 96),
                              (440, 88), (480, 76), (515, 66), (540, 62), (562, 64), (590, 74), (625, 90),
                              (660, 100), (720, 104), (780, 104), (980, 110)]]
# Salisbury Crags: the near-level cliff top rising gently to the prow, then the steep north end
CRAGS = [R(x, y) for x, y in [(560, 140), (600, 112), (640, 102), (700, 98), (760, 94), (810, 89), (826, 90),
                               (834, 98), (848, 112), (880, 140), (930, 165), (990, 190)]]
SUMMIT = R(540, 62)


def ss(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def build(mode, W, H):
    c = PAL(mode)
    s = Svg(W, H)
    lit_left = c["light"] == "left"
    lt = -1 if lit_left else 1
    s.rect(0, 0, W, H, s.vgrad(c["sky"], 0, 620))
    if mode == "night":
        moon = (1380, 120)
        mopen(s, "stars", "stars")
        stars(s, random.Random(17), 170, 420, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 80
              or y > sky_y(HILL_D, x) - 8 or (x < 640 and y < 360 and int(x * 7 + y) % 3 != 0))  # thin the title box
        mclose(s)
        s.circle(*moon, 120, s.rgrad([(0, "#c9c3ef", 0.3), (1, "#c9c3ef", 0)], *moon, 120))
        s.circle(*moon, 38, c["moon"])
    else:
        if mode == "dusk":
            s.circle(1560, 420, 280, s.rgrad([(0, "#ffe2b0", 0.4), (1, "#ffe2b0", 0)], 1560, 420, 280))
        mopen(s, "clouds", "clouds")
        cloud_mass(s, 1360, 110, 240, 50, 4, *c["cloud"], light=lt)
        cloud_mass(s, 1530, 210, 150, 34, 9, *c["cloud"], light=lt)
        mclose(s)

    SX, SY = SUMMIT

    # ---------------------------------------------------------------- the Lion's Head crown (knuckled basalt)
    # rock knuckles stand a little above the smooth hill skyline, so they are drawn first and the hill under them
    def knuckles(x):
        k = 0.0
        for (cx, hh, ww) in [(SX - 58, 4, 44), (SX - 18, 7, 44), (SX + 18, 9, 40), (SX + 52, 5, 36),
                             (SX + 140, 4, 56)]:
            u = abs(x - cx) / (ww / 2)
            if u < 1:
                k = max(k, hh * math.cos(u * math.pi / 2) ** 0.6)
        return k

    def crown_top(x):
        return sky_y(HILL_D, x) - knuckles(x)

    # ---------------------------------------------------------------- the hill (Holyrood Park)
    hd = path(HILL_D + [(1650, 700), (-30, 700)])
    s.p(hd, c["grass"])
    hc = s.clip(hd)
    s.add(f'<g clip-path="url(#{hc})">')
    # Whinny Hill's lower lit face and the shaded fall toward Hunter's Bog
    s.p(smooth_path([(-30, 400), (200, 380), (420, 372), (600, 392), (700, 430), (760, 520), (760, 700), (-30, 700)]),
        c["grass_mid"])
    # the summit cone in darker heath (ref-1: the cone is browner than Whinny Hill's grass), its far flank shaded
    cone = [(SX - 250, sky_y(HILL_D, SX - 250) - 4), (SX - 170, SY + 150), (SX - 110, SY + 250), (SX + 10, SY + 300),
            (SX + 150, SY + 270), (SX + 260, SY + 200), (SX + 330, sky_y(HILL_D, SX + 330) + 30),
            (SX + 330, sky_y(HILL_D, SX + 330) - 4)]
    top_run = [(x, y - 3) for x, y in HILL_D if SX - 250 <= x <= SX + 330]
    s.p(smooth_path(top_run[::-1] + cone[1:-1]), c["heath"])
    flank = [(SX + 30 * (-lt), SY), (SX + 120 * (-lt), SY + 60), (SX + 220 * (-lt), SY + 140), (SX + 200 * (-lt), SY + 230),
             (SX + 110 * (-lt), SY + 250), (SX + 40 * (-lt), SY + 150)]
    s.p(smooth_path(flank), c["heath_sh"])
    # the worn footpath from Holyrood up the Hunter's Bog side to the summit, with two walkers on it
    trail = [(330, 640), (440, 588), (560, 552), (640, 508), (676, 462), (700, 424), (760, 392), (826, 360),
             (858, 316), (905, 272), (948, 236), (SX - 46, SY + 52)]
    for (a, b, wdt) in [(0, 6, 5.4), (5, len(trail), 3.6)]:
        s.add(f'<path d="{smooth_path(trail[a:b], close=False)}" stroke="{c["road"]}" stroke-width="{wdt}" '
              f'stroke-linecap="round" stroke-linejoin="round" fill="none"/>')
    s.add("</g>")

    # the crown: columnar blocks under the knuckles, each with its own stepped foot, a lit face toward the light
    # and a shaded side; the Lion's Haunch a lower band of crags right of the summit; outcrops along Whinny Hill
    rg = random.Random(4)

    def crag_run(x0, x1, depth, seed, rough=1.0):
        """One continuous crown: top = the skyline (with its knuckles), a stepped columnar foot, then lit facets
        and narrow clefts inside it (never separate prongs against the sky)."""
        g = random.Random(seed)
        top = [(float(x), crown_top(x) - 1) for x in range(int(x0), int(x1) + 1, 4)]
        ft = []
        x = float(x1)
        while x > x0:
            w = min(x - x0, g.uniform(14, 26))
            d = max(4.0, depth(x - w / 2)) * g.uniform(0.8, 1.05)
            ft += [(x, sky_y(HILL_D, x) + d), (x - w, sky_y(HILL_D, x - w) + d)]
            x -= w
        ft.append((x0, sky_y(HILL_D, x0) + 2))
        body = top + ft
        s.p(path(body), c["rock"])
        cid = s.clip(path(body))
        s.add(f'<g clip-path="url(#{cid})">')
        x = x0 + g.uniform(0, 8)
        while x < x1:
            w = g.uniform(22, 40)
            d = depth(x + w / 2) + 6
            yt = crown_top(x) - 4
            if lit_left:
                s.p(path([(x, yt), (x + w * 0.55, crown_top(x + w * 0.55) - 4), (x + w * 0.5 - 3, yt + d + 20),
                          (x - 3, yt + d + 20)]), c["rock_lit"])
            else:
                s.p(path([(x + w * 0.45, crown_top(x + w * 0.45) - 4), (x + w, crown_top(x + w) - 4),
                          (x + w + 3, yt + d + 20), (x + w * 0.5 + 3, yt + d + 20)]), c["rock_lit"])
            ex = x + w * (0.8 if lit_left else 0.1)
            s.p(path([(ex, crown_top(ex) + 6), (ex + 6.5, crown_top(ex) + 8), (ex - 10 * lt, crown_top(ex) + d + 20),
                      (ex - 18 * lt, crown_top(ex) + d + 20)]), c["rock_sh"])
            x += w
        s.add("</g>")

    # the summit knob with the crags of its steep west face running down the left flank (ref-1), shallow on the east
    crag_run(SX - 170, SX + 70, lambda x: 12 + 62 * math.exp(-((x - (SX - 36)) / 62.0) ** 2)
             + 26 * math.exp(-((x - (SX - 120)) / 36.0) ** 2), 41)
    # the Lion's Haunch: a lower band of crags right of the summit
    crag_run(SX + 104, SX + 196, lambda x: 10 + 18 * math.sin(math.pi * max(0, min(1, (x - SX - 104) / 92))), 42)
    # boulders spilled below the crown
    for (bx, by, br) in []:  # (boulders below the crown read as floating specks)
        galib.boulder(s, bx, by, br, c["rock_lit"], c["rock"], seed=int(bx), light=lt)
    with galib.mark(s, "walkers", "people"):
        for (wx, wy, hh, col) in [(700, 426, 16, c["person"][1]), (905, 274, 13, c["person"][0])]:
            s.rect(wx - 2.6, wy - hh, 5.2, hh * 0.72, col)
            s.rect(wx - 2.2, wy - hh * 0.3, 1.8, hh * 0.3, c["rail"])
            s.rect(wx + 0.4, wy - hh * 0.3, 1.8, hh * 0.3, c["rail"])
            s.circle(wx, wy - hh - 2.4, 2.6, c["skin"])

    # gorse: few big ragged thickets seated on the slope (foot follows the ground, short tongues down), dark spiny
    # body, the flowering gold on its sun-side top in broken patches
    def gorse(gx, gy, w, hgt, seed, slope=0.0):
        gg = random.Random(seed)
        base = lambda x: gy + slope * (x - gx)
        top = []
        n = max(6, int(w / 16))
        for k in range(n + 1):
            t = k / n
            hump = math.sin(math.pi * t) ** 0.6
            top.append((gx + w * t, base(gx + w * t) - hgt * (0.25 + 0.75 * hump) * gg.uniform(0.7, 1.15)))
        foot = []
        for k in range(n, -1, -1):
            t = k / n
            foot.append((gx + w * t + gg.uniform(-3, 3), base(gx + w * t) + gg.uniform(2, 9) * (k % 2 + 0.4)))
        body = top + foot
        s.p(path(body), c["gorse_bush"])
        cid = s.clip(path(body))
        s.add(f'<g clip-path="url(#{cid})">')
        # shaded lower skirt
        s.p(path([(x, y + hgt * 0.55) for x, y in top] + [(x, y + 20) for x, y in foot]), c["gorse_deep"])
        s.add("</g>")
        if True:  # (night: the blooms in a muted moonlit gold, one more land value): rounded clumps along the sun-side top, each a blob seated into the bush (part of
            # its ragged top), a few lower clumps on the face; fewer on the shaded end
            for k in range(1, n):
                x, y = top[k]
                t = k / n
                if gg.random() < (0.85 if (t < 0.65) == lit_left else 0.45):
                    r = hgt * gg.uniform(0.28, 0.4)
                    s.p(blob(x + gg.uniform(-4, 4), y + r * 0.55, r * 1.25, r * 0.85, gg, n=7, jitter=0.18), c["gorse"])
            for k in range(2):
                x, y = top[gg.randint(1, n - 1)]
                r = hgt * 0.24
                s.p(blob(x, y + hgt * 0.55, r * 1.2, r * 0.8, gg, n=7, jitter=0.18), c["gorse_sh"])

    # (gorse on the hill is drawn after the crags polygon so the crags' slope never covers it)

    # ---------------------------------------------------------------- Salisbury Crags
    cd = path(CRAGS_D + [(1650, 700), (900, 700)])
    s.p(cd, c["grass"])
    cc = s.clip(cd)
    s.add(f'<g clip-path="url(#{cc})">')
    # the great slope below the crags faces the viewer: a lit upper band and a shaded lower one
    s.p(smooth_path([(900, 480), (1060, 410), (1250, 392), (1450, 386), (1650, 410), (1650, 700), (900, 700)]), c["grass_mid"])

    def foot(x):
        """The cliff's foot: nearly level (ref-1), so the cliff grows out of the rising slope at its south end."""
        return 336 - 0.03 * (x - 1100)

    def ch(x):
        return max(0.0, foot(x) - sky_y(CRAGS_D, x))

    xs = [x for x, _ in CRAGS_D if 1088 <= x <= 1548]
    # the scree apron first (pale), seated on the slope: a continuous band under the whole cliff, tongues down
    gg = random.Random(9)
    apr_top = [(x, sky_y(CRAGS_D, x) + ch(x) - 2) for x in xs if ch(x) > 2]
    apr_bot = []
    for x, y in apr_top[::-1]:
        tongue = 10 + 14 * (0.5 + 0.5 * math.sin(x / 23.0 + 1.3)) * gg.uniform(0.7, 1.1)
        apr_bot.append((x, y + 16 + tongue * min(1, ch(x) / 40)))
    s.p(smooth_path(apr_top + apr_bot), c["scree"])
    # the Radical Road: a pale terrace along the apron's foot, then down the slope toward Holyrood (left)
    rd = [(1530, foot(1530) + 40), (1400, foot(1400) + 42), (1250, foot(1250) + 40), (1120, foot(1120) + 34),
          (1040, 378), (960, 430), (900, 470)]
    s.add(f'<path d="{smooth_path(rd, close=False)}" stroke="{c["road"]}" stroke-width="6.5" '
          f'stroke-linecap="round" fill="none"/>')
    # the cliff: one body from the skyline to a ragged foot (buttress toes), tallest at the prow
    top_pts = [(x, sky_y(CRAGS_D, x) - 1) for x in xs]
    toe = []
    for x in xs[::-1]:
        toe.append((x, sky_y(CRAGS_D, x) + ch(x) + (3 if int(x / 37) % 2 else -2)))
    s.p(path(top_pts + toe), c["rock"])
    cliff = path(top_pts + toe)
    kc = s.clip(cliff)
    s.add(f'<g clip-path="url(#{kc})">')
    # broad lit buttresses of varied width with narrow shaded gullies between (no barcode), leaning with the dip
    cg = random.Random(5)
    x = 1086
    while x < 1540:
        w = cg.uniform(46, 96)
        gap = cg.uniform(10, 22)
        yt = sky_y(CRAGS_D, x) - 6
        yb = foot(x) + 10
        if lit_left:
            s.p(path([(x, yt), (x + w * 0.62, yt), (x + w * 0.56 - 6, yb), (x - 4, yb)]), c["rock_lit"])
        else:
            s.p(path([(x + w * 0.38, yt), (x + w, yt), (x + w - 6, yb), (x + w * 0.44 - 4, yb)]), c["rock_lit"])
        gx = x + w + gap * 0.3
        s.p(path([(gx, yt), (gx + gap * 0.5, yt), (gx + gap * 0.3 - 4, yb), (gx - gap * 0.2 - 6, yb)]), c["rock_sh"])
        x += w + gap
    # the cliff-top lip: a lit edge along the whole skyline (the sill's top), and the prow's lit north face
    lip = [(x, y) for x, y in top_pts if ch(x) > 14]
    s.p(path(lip + [(x, y + 7) for x, y in lip[::-1]]), c["rock_top"])
    s.add("</g>")
    # the prow: the steep north end, a shaded face falling from the cliff top to the slope
    px_ = 1500
    s.p(path([(px_, sky_y(CRAGS_D, px_) - 1), (1540, sky_y(CRAGS_D, 1540)), (1548, foot(1548) + 8),
              (1508, foot(1508) + 12)]), c["rock"])
    s.add("</g>")

    # gorse thickets, few and big, on both slopes (seated on their ground lines)
    for (gx, gy, w, hg, sd, sl) in [(40, 520, 230, 34, 1, -0.06), (420, 486, 170, 28, 3, -0.04),
                                    (1150, 470, 200, 32, 12, -0.05), (1390, 446, 150, 26, 13, 0.0),
                                    (960, 520, 120, 26, 14, 0.05)]:
        gorse(gx, gy, w, hg, sd, sl)

    # ---------------------------------------------------------------- Holyrood: palace, Dynamic Earth, trees
    def crowns(y0, x0, x1, size, seed, col, sh):
        gg = random.Random(seed)
        x = x0
        while x < x1:
            r = size * gg.uniform(0.7, 1.2)
            cy = y0 - gg.uniform(0, size * 0.4)
            s.p(smooth_path([(x - r, cy + r * 0.4), (x - r * 0.8, cy - r * 0.5), (x, cy - r), (x + r * 0.8, cy - r * 0.5),
                             (x + r, cy + r * 0.4)]), col)
            sx = (x + r * 0.1, x + r) if lit_left else (x - r, x - r * 0.1)
            s.p(smooth_path([(sx[0], cy - r * 0.6), (sx[1], cy - r * 0.2), (sx[1], cy + r * 0.4), (sx[0], cy + r * 0.4)]), sh)
            x += r * gg.uniform(1.1, 1.6)
    s.rect(-30, 560, 1700, 470, c["tree_sh"])
    crowns(582, -20, 1660, 30, 1, c["tree"], c["tree_sh"])
    # Holyrood Palace (grey stone, round corner towers with conical caps), left of centre
    px0, py0 = 300, 590
    s.rect(px0, py0 - 40, 180, 40, c["stone"])
    s.rect(px0 + (120 if lit_left else 0), py0 - 40, 60, 40, c["stone_sh"])
    for tx_ in (px0 - 8, px0 + 30):
        s.rect(tx_, py0 - 62, 22, 62, c["stone"])
        s.p(path([(tx_ - 2, py0 - 62), (tx_ + 24, py0 - 62), (tx_ + 11, py0 - 82)]), c["slate"])
    s.p(path([(px0 + 48, py0 - 40), (px0 + 182, py0 - 40), (px0 + 176, py0 - 50), (px0 + 54, py0 - 50)]), c["slate"])
    for k in range(5):
        s.rect(px0 + 62 + k * 22, py0 - 33, 8, 11, c["lit"] if (c["lit"] and k % 3 != 1) else c["win"])
        s.rect(px0 + 62 + k * 22, py0 - 17, 8, 11, c["lit"] if (c["lit"] and k % 2) else c["win"])
    s.rect(px0 + 18, py0 - 118, 2.6, 40, c["rail"])
    mopen(s, "saltire", "flags")
    fx, fy = px0 + 20, py0 - 118
    s.rect(fx, fy, 30, 19, c["flag"][0])
    s.add(f'<path d="M{fx},{fy} L{fx + 30},{fy + 19} M{fx + 30},{fy} L{fx},{fy + 19}" stroke="{c["flag"][1]}" stroke-width="3.6"/>')
    mclose(s)
    # Our Dynamic Earth: the white tent roof on its masts
    dx0, dy0 = 860, 584
    s.p(path([(dx0 - 90, dy0), (dx0 - 70, dy0 - 18), (dx0 - 45, dy0 - 10), (dx0 - 20, dy0 - 26), (dx0 + 5, dy0 - 12),
              (dx0 + 30, dy0 - 28), (dx0 + 55, dy0 - 12), (dx0 + 80, dy0 - 20), (dx0 + 96, dy0)]), c["white"])
    s.p(path([(dx0 + 30, dy0 - 28), (dx0 + 55, dy0 - 12), (dx0 + 80, dy0 - 20), (dx0 + 96, dy0), (dx0 + 30, dy0)])
        if lit_left else path([(dx0 - 90, dy0), (dx0 - 70, dy0 - 18), (dx0 - 45, dy0 - 10), (dx0 - 45, dy0)]), c["white_sh"])
    for mx in (-70, -20, 30, 80):
        s.rect(dx0 + mx - 1.3, dy0 - 40, 2.6, 22, c["rail"])

    # ---------------------------------------------------------------- the Old Town grown on tiers
    P = c["P"]

    def tenement(x, y, w, h, g, crow, front_ink):
        """A sandstone tenement: lit front plane, shaded side plane away from the light, slate roof (ridge or a
        crow-stepped gable to the front), chimney stacks with pots, window dashes by storey."""
        sw = w * 0.3
        sx = x + w if lit_left else x - sw
        top = y - h
        s.rect(x, top, w, h + 80, front_ink)
        s.p(path([(sx, top - (0 if crow else 0)), (sx + sw, top - sw * 0.2) if lit_left else (sx + sw, top),
                  (sx + sw, y + 80) if lit_left else (sx + sw, y + 80), (sx, y + 80)]) if lit_left else
            path([(sx + sw, top), (sx, top - sw * 0.2), (sx, y + 80), (sx + sw, y + 80)]), c["stone_sh"])
        chims = []
        if crow:
            # crow-stepped gable facing us, the roof's slate slope running back over the side wall
            rise = w * 0.55
            steps = 3
            pts = [(x, top)]
            for k in range(steps):
                yy = top - rise * (k + 1) / (steps + 0.6)
                pts += [(x + w * 0.5 * k / steps, yy), (x + w * 0.5 * (k + 1) / steps, yy)]
            apex = top - rise
            pts += [(x + w * 0.5 - w * 0.06, apex), (x + w * 0.5 + w * 0.06, apex)]
            right = [(2 * (x + w / 2) - px, py) for px, py in pts[::-1]]
            s.p(path([(sx if lit_left else sx + sw, top), (sx + sw * 0.9 if lit_left else sx + sw * 0.1, top - rise - sw * 0.2),
                      (x + w * 0.5, apex)]), c["slate_sh"])
            s.p(path(pts + right), front_ink)
            chims.append((x + w * 0.5 - w * 0.08, apex, w * 0.16))
        else:
            rh = w * 0.26
            s.p(path([(x - 2, top + 1), (x + w + 2, top + 1), (x + w - rh * 0.4, top - rh), (x + rh * 0.4, top - rh)]),
                c["slate"])
            hx0 = x + w * 0.5 if lit_left else x - 2
            s.p(path([(hx0, top + 1), (hx0 + w * 0.5 + 2, top + 1), (hx0 + w * 0.5 - rh * 0.4 if lit_left else hx0 + w * 0.5, top - rh),
                      (hx0, top - rh)]), c["slate_sh"])
            s.p(path([(sx, top + 1), (sx + sw, top + 1 - sw * 0.2), (sx + sw * 0.6, top - rh), (sx, top - rh)]) if lit_left
                else path([(sx + sw, top + 1), (sx, top + 1 - sw * 0.2), (sx + sw * 0.4, top - rh), (sx + sw, top - rh)]),
                c["slate_sh"])
            chims += [(x + 1, top - rh, w * 0.16), (x + w - 1 - w * 0.16, top - rh, w * 0.16)]
        for (cx_, cy_, cw) in chims:
            cw = max(cw, galib.GRAIN_D)
            chh = max(galib.GRAIN_D * 1.3, w * 0.2)
            s.rect(cx_, cy_ - chh, cw, chh + 2, c["stone_mid"])
            s.rect(cx_ + (cw * 0.55 if lit_left else 0), cy_ - chh, cw * 0.45, chh + 2, c["stone_dk"])
            for q in range(0):
                s.rect(cx_ + cw * (0.15 + 0.45 * q), cy_ - chh - 3.2, max(galib.ACCENT_D, cw * 0.25), 3.2, c["chimney"])
        # windows: one dash per bay per storey
        sto = 3 if h < 90 else 4
        bays = 2 if w < 50 else 3
        ww = max(galib.GRAIN_D, w * 0.12)
        wh = ww * 1.7
        if w >= 44 or c["lit"]:
            for r in range(sto):
                yy = top + h * (r + 0.3) / sto
                xs_ = [x + w * (q + 0.5) / bays - ww / 2 for q in range(bays)]
                galib._wins(s, P, xs_, yy, ww, wh, P.night, g)

    def tier(y, x0, x1, wr, hr, seed, gaps, crow_share=0.35, spire=None):
        g = random.Random(seed)
        x = x0
        items = []
        while x < x1:
            if any(a <= x <= b for a, b in gaps):
                b = [bb for aa, bb in gaps if aa <= x <= bb][0]
                x = b + 0.5
                continue
            # a cluster of 2-5 tenements of different heights, then a close (gap)
            k = g.randint(2, 5)
            for _ in range(k):
                w = g.uniform(*wr)
                h = g.uniform(*hr)
                items.append((x, w, h, g.random() < crow_share, g.random()))
                x += w + g.uniform(-1, 1.5)
                if x >= x1:
                    break
            x += g.uniform(wr[0] * 0.4, wr[0] * 0.9)
        # trees in the closes behind the row
        crowns(y - hr[0] * 0.45, x0, x1, wr[0] * 0.7, seed + 50, c["tree2"], c["tree_sh"])
        for (xx, w, h, crow, r) in items:
            if spire and xx <= spire[0] <= xx + w:
                continue
            tenement(xx, y + g.uniform(-3, 3), w, h, g, crow, c["stone"] if r < 0.6 else c["stone_mid"])
        if spire:
            tx, tw, th = spire
            s.rect(tx, y - th, tw, th + 60, c["stone"])
            s.rect(tx + (tw / 2 if lit_left else 0), y - th, tw / 2, th + 60, c["stone_sh"])
            for k in range(3):
                s.rect(tx + tw * 0.32, y - th + 16 + k * 26, tw * 0.36, 9, c["win"] if not c["lit"] else c["lit"])
            s.rect(tx - 3, y - th - 6, tw + 6, 6, c["stone_mid"])
            sp = [(tx, y - th - 6), (tx + tw / 2, y - th - tw * 3.2), (tx + tw, y - th - 6)]
            s.p(path(sp), c["slate"])
            s.p(path([sp[1], sp[2] if lit_left else sp[0], (tx + tw / 2, y - th - 6)]), c["slate_sh"])
            for px2 in (tx - 3, tx + tw - 3):
                s.p(path([(px2, y - th - 6), (px2 + 3, y - th - 22), (px2 + 6, y - th - 6)]), c["stone_mid"])

    tier(644, 420, 1500, (30, 40), (40, 66), 7, gaps=[(700, 740), (1110, 1150)], crow_share=0.0,
         spire=(1010, 22, 92))
    tier(704, -20, 1360, (34, 50), (58, 92), 8, gaps=[(250, 290), (560, 610), (880, 930)], crow_share=0.35)
    crowns(744, 440, 860, 30, 5, c["tree2"], c["tree_sh"])
    tier(758, -20, 470, (46, 64), (76, 116), 9, gaps=[(180, 214)], crow_share=0.4)
    tier(762, 840, 1340, (46, 64), (72, 110), 10, gaps=[(1060, 1100)], crow_share=0.4)

    # ---------------------------------------------------------------- foreground: the wooded slope, Regent Road's
    # parapet, the Burns Monument, a sycamore at the right edge, people at the parapet
    s.p(smooth_path([(-30, 780), (400, 770), (900, 786), (1300, 774), (1650, 786)], close=False)
        + " L1650,1040 L-30,1040 Z", c["tree_sh"])
    crowns(802, -20, 1660, 44, 3, c["tree"], c["tree_sh"])
    # the road and its parapet (calm foot)
    s.rect(-30, 900, 1700, 140, c["parapet_sh"])
    s.rect(-30, 936, 1700, 110, c["setts"])
    s.rect(-30, 860, 1700, 44, c["parapet"])
    s.rect(-30, 860, 1700, 8, c["parapet_sh"])
    for k in range(0, 1700, 90):
        s.rect(k - 30, 868, 3, 36, c["parapet_sh"])
    if c["lit"]:
        mopen(s, "lights", "lights")
        for lx in (160, 620, 1080, 1460):
            s.circle(lx, 820, 60, s.rgrad([(0, c["lit"], 0.35), (1, c["lit"], 0)], lx, 820, 60))
        mclose(s)
    for lx in (160, 620, 1080, 1460):  # cast-iron street lamps
        s.rect(lx - 2, 820, 4, 50, c["rail"])
        s.p(path([(lx - 7, 820), (lx + 7, 820), (lx + 4, 806), (lx - 4, 806)]), c["lit"] or c["rail"])
    # the Burns Monument: a Greek round temple (columns, a stepped base and a ribbed cupola)
    bx, by = 320, 862
    s.rect(bx - 70, by - 30, 140, 30, c["mon_sh"])
    s.rect(bx - 60, by - 48, 120, 18, c["mon"])
    s.rect(bx - 50, by - 140, 100, 92, c["stone_dk"])
    for k in range(6):
        cx_ = bx - 46 + k * 18.4
        s.rect(cx_, by - 140, 8, 92, c["mon"] if (k < 4) == lit_left else c["mon_sh"])
    s.rect(bx - 56, by - 156, 112, 16, c["mon"])
    s.p(f"M{bx - 48},{by - 156} C{bx - 46},{by - 196} {bx + 46},{by - 196} {bx + 48},{by - 156} Z", c["mon"])
    s.p(f"M{bx},{by - 186} C{bx + 30},{by - 184} {bx + 46},{by - 176} {bx + 48},{by - 156} L{bx},{by - 156} Z"
        if lit_left else f"M{bx},{by - 186} C{bx - 30},{by - 184} {bx - 46},{by - 176} {bx - 48},{by - 156} L{bx},{by - 156} Z",
        c["mon_sh"])
    s.p(path([(bx - 6, by - 186), (bx + 6, by - 186), (bx + 3, by - 206), (bx - 3, by - 206)]), c["mon"])
    # sycamore at the right edge
    tx, ty = 1520, 900
    s.p(path([(tx - 12, ty), (tx + 14, ty), (tx + 9, ty - 150), (tx + 40, ty - 230), (tx + 32, ty - 234),
              (tx + 2, ty - 170), (tx - 30, ty - 226), (tx - 38, ty - 220), (tx - 6, ty - 150)]), c["trunk"])
    sg_ = random.Random(14)
    for (dx, dy, r) in [(-110, -200, 62), (-40, -270, 74), (60, -280, 80), (140, -220, 70), (20, -190, 58),
                        (-150, -150, 44), (120, -150, 50)]:
        cx_, cy_ = tx + dx, ty + dy
        d = blob(cx_, cy_, r * 1.1, r * 0.9, sg_, n=9, jitter=0.14)
        s.p(d, c["tree_sh"])
        cid = s.clip(d)
        s.add(f'<g clip-path="url(#{cid})">')
        s.p(blob(cx_ + lt * r * 0.32, cy_ - r * 0.32, r, r * 0.8, sg_, n=8, jitter=0.16), c["tree"])
        s.add("</g>")
    # people at the parapet looking at the hill
    for k, (hx, sc) in enumerate([(700, 1.0), (730, 0.95), (1180, 1.05)]):
        col = c["person"][k % 3]
        hy = 900
        s.p(path([(hx - 8 * sc, hy), (hx - 6 * sc, hy - 40 * sc), (hx + 6 * sc, hy - 40 * sc), (hx + 8 * sc, hy)]), col)
        s.circle(hx, hy - 46 * sc, 6 * sc, c["skin"])
    # gulls (moving)
    mopen(s, "birds", "birds")
    if mode != "night":
        for (gx, gy, sc) in [(620, 300, 1.4), (680, 330, 1.0), (1240, 520, 1.2)]:
            s.p(f"M{gx - 16 * sc},{gy - 4 * sc} Q{gx - 7 * sc},{gy - 8 * sc} {gx},{gy} Q{gx + 7 * sc},{gy - 8 * sc} "
                f"{gx + 16 * sc},{gy - 4 * sc} Q{gx + 7 * sc},{gy - 3 * sc} {gx},{gy + 3 * sc} Q{gx - 7 * sc},{gy - 3 * sc} "
                f"{gx - 16 * sc},{gy - 4 * sc} Z", c["gull"])
            s.p(f"M{gx + 12 * sc},{gy - 4.6 * sc} L{gx + 16 * sc},{gy - 4 * sc} L{gx + 12 * sc},{gy - 3 * sc} Z", c["gull_dk"])
    mclose(s)
    return s.text()


HILL_D = catmull(HILL)
CRAGS_D = catmull(CRAGS)

if __name__ == "__main__":
    if "GA_OUT" not in os.environ:
        sys.exit("export GA_OUT=<night>/renders/golden-age first")
    galib.render_set(build, "arthurs-seat", hours=("noon", "night"), wall_mode="dusk", layers=True)
