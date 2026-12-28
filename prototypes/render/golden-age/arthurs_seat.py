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
        gorse=P["flag_yellow"] if not night else P.ink("hill", 1), gorse_sh=P.ink("thatch", 1),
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
        person=[P["flag_blue"], P["hiker"] if not night else P.ink("wall", 2), P.ink("conifer", 1)], skin=P.ink("wall", 1) if not night else P.ink("wall", 2),
        moon=P["moon"], light="right" if mode in ("night", "dusk") else "left")
    c["P"] = P
    return c


def R(x, y):
    """ref-1 pixel -> poster frame (summit at 1000,170)."""
    return ((x - 540) * 1.75 + 1000, (y - 62) * 2.4 + 170)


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
        galib.glow(s, *moon, 120, "#c9c3ef", 0.3)
        s.circle(*moon, 38, c["moon"])
    else:
        if mode == "dusk":
            galib.glow(s, 1560, 420, 280, "#ffe2b0", 0.4)
        mopen(s, "clouds", "clouds")
        cloud_mass(s, 1300, 70, 220, 46, 4, *c["cloud"], light=lt)
        mclose(s)

    SX, SY = SUMMIT
    # c4: the hill is the hero: the whole park (crown, crags, slopes) drawn 1.2x about the summit, the summit moved
    # to (920, 150) (57 % of the width), the town lowered beneath it
    HK, HX, HY = 1.2, 920, 150
    TF = f"translate({HX},{HY}) scale({HK}) translate({-SX},{-SY})"
    s.add(f'<g transform="{TF}">')

    # ---------------------------------------------------------------- the Lion's Head crown (knuckled basalt)
    # rock knuckles stand a little above the smooth hill skyline, so they are drawn first and the hill under them
    def knuckles(x):
        k = 0.0
        for (cx, hh, ww) in [(SX - 64, 5, 38), (SX - 24, 10, 34), (SX + 14, 14, 50), (SX + 54, 7, 28),
                             (SX + 140, 5, 60)]:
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
        # the foot: one slanting point per broad step (no columnar teeth)
        ft = []
        x = float(x1)
        while x > x0:
            w = min(x - x0, g.uniform(34, 62))
            d = max(4.0, depth(x - w / 2)) * g.uniform(0.8, 1.05)
            ft.append((x - w * g.uniform(0.3, 0.7), sky_y(HILL_D, x - w / 2) + d))
            x -= w
        ft = [(x1, sky_y(HILL_D, x1) + 2)] + ft + [(x0, sky_y(HILL_D, x0) + 2)]
        body = top + ft
        s.p(path(body), c["rock"])
        cid = s.clip(path(body))
        s.add(f'<g clip-path="url(#{cid})">')
        # a few unequal broken facets: each a lit plane on the knuckle's sun side whose foot is a slanting ledge
        # (bedding dips gently), a short shaded cleft at some joints, never full-height strips
        x = x0 + g.uniform(0, 6)
        k = 0
        while x < x1 - 8:
            w = min(x1 - x, g.uniform(26, 40) if k % 2 else g.uniform(52, 86))
            d = depth(x + w / 2) + 4
            a, b = (x, x + w * 0.66) if lit_left else (x + w * 0.34, x + w)
            tp = [(xx, crown_top(xx) - 4) for xx in [a + (b - a) * t / 6 for t in range(7)]]
            dd = d * g.uniform(0.55, 0.95)
            tilt = g.uniform(4, 12)
            s.p(path(tp + [(b - 3 * lt, crown_top(b) + dd - tilt), (a, crown_top(a) + dd + tilt)]), c["rock_lit"])
            if k % 3 != 1:
                ex = x + w if lit_left else x
                s.p(path([(ex - 4, crown_top(ex) + 3), (ex + 4, crown_top(ex) + 3),
                          (ex - 8 * lt, crown_top(ex) + dd * 0.7)]), c["rock_sh"])
            x += w
            k += 1
        s.add("</g>")

    # the summit knob with the crags of its steep west face running down the left flank (ref-1), shallow on the east
    crag_run(SX - 170, SX + 70, lambda x: 12 + 62 * math.exp(-((x - (SX - 36)) / 62.0) ** 2)
             + 26 * math.exp(-((x - (SX - 120)) / 36.0) ** 2), 41)
    # the Lion's Haunch: a lower band of crags right of the summit
    crag_run(SX + 104, SX + 196, lambda x: 10 + 18 * math.sin(math.pi * max(0, min(1, (x - SX - 104) / 92))), 42)
    # boulders spilled below the crown
    for (bx, by, br) in []:  # (boulders below the crown read as floating specks)
        galib.boulder(s, bx, by, br, c["rock_lit"], c["rock"], seed=int(bx), light=lt)
    s.add("</g>")
    with galib.mark(s, "walkers", "people"):
        s.add(f'<g transform="{TF}">')
        for (wx, wy, hh, col) in [(700, 426, 16, c["person"][1]), (905, 274, 13, c["person"][0])]:
            s.rect(wx - 2.6, wy - hh, 5.2, hh * 0.72, col)
            s.rect(wx - 2.2, wy - hh * 0.3, 1.8, hh * 0.3, c["rail"])
            s.rect(wx + 0.4, wy - hh * 0.3, 1.8, hh * 0.3, c["rail"])
            s.circle(wx, wy - hh - 2.4, 2.6, c["skin"])
        s.add("</g>")
    s.add(f'<g transform="{TF}">')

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
        # the cliff grows out of the rising slope at its south end (zero height there), full height toward the prow
        return max(0.0, foot(x) - sky_y(CRAGS_D, x)) * ss((x - 1050) / 190.0)

    xs = [x for x, _ in CRAGS_D if 1050 <= x <= 1548]
    # the scree apron first, seated on the slope and joined to it: ragged tongues of unequal length
    gg = random.Random(9)
    apr_top = [(x, sky_y(CRAGS_D, x) + ch(x) - 2) for x in xs if ch(x) > 2]
    apr_bot = []
    for i, (x, y) in enumerate(apr_top[::-1]):
        if i % 4:
            continue
        tongue = gg.choice([6, 12, 20]) * gg.uniform(0.8, 1.2)
        apr_bot.append((x, y + 10 + tongue * min(1, ch(x) / 50)))
    s.p(smooth_path(apr_top + apr_bot), c["scree"])
    # the Radical Road: only its lower run, slanting down the slope toward Holyrood (no ruled underline)
    rd = [(1180, foot(1180) + 30), (1100, 372), (1030, 400), (960, 440), (900, 476)]
    s.add(f'<path d="{smooth_path(rd, close=False)}" stroke="{c["road"]}" stroke-width="6" '
          f'stroke-linecap="round" fill="none"/>')
    # the cliff: ONE dark wall from the skyline to a ragged foot, tallest at the prow
    top_pts = [(x, sky_y(CRAGS_D, x) - 1) for x in xs]
    toe = []
    for x in xs[::-1]:
        toe.append((x, sky_y(CRAGS_D, x) + ch(x)))
    s.p(path(top_pts + toe), c["rock"])
    cliff = path(top_pts + toe)
    kc = s.clip(cliff)
    s.add(f'<g clip-path="url(#{kc})">')
    # a few broad lit facets of unequal width with slanting edges and a ledge foot (bedding dips south); the dark
    # wall shows between them as gaps of different widths (never a barcode)
    for (fa, fw, fd, lean) in [(1080, 196, 0.5, 44), (1300, 54, 0.7, 30), (1376, 128, 0.42, 48)]:
        yt = sky_y(CRAGS_D, fa) - 6
        yb = sky_y(CRAGS_D, fa) + max(ch(fa + fw / 2), 12) * fd
        if lit_left:
            q = [(fa, yt), (fa + fw, sky_y(CRAGS_D, fa + fw) - 6), (fa + fw - lean, yb - 6), (fa - lean * 0.3, yb + 4)]
        else:
            q = [(fa, sky_y(CRAGS_D, fa) - 6), (fa + fw, sky_y(CRAGS_D, fa + fw) - 6), (fa + fw + lean * 0.3, yb + 4),
                 (fa + lean, yb - 6)]
        s.p(path(q), c["rock_lit"])
    s.add("</g>")
    # the prow: the steep north end, a shaded face falling from the cliff top to the slope
    px_ = 1500
    s.p(path([(px_, sky_y(CRAGS_D, px_) - 1), (1540, sky_y(CRAGS_D, 1540)), (1548, foot(1548) + 8),
              (1508, foot(1508) + 12)]), c["rock"])
    s.add("</g>")

    # gorse thickets, few and big, on both slopes (seated on their ground lines)
    for (gx, gy, w, hg, sd, sl) in [(300, 470, 200, 30, 3, -0.04), (1150, 470, 200, 32, 12, -0.05)]:
        gorse(gx, gy, w, hg, sd, sl)
    s.add("</g>")  # end of the hill group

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
    def tree_mass(cx, base, w, h, seed, under=True):
        """A stand of broadleaves as ONE ragged mass: dark body, a lit crown side toward the sun, 3-5 lobes."""
        gg = random.Random(seed)
        n = gg.randint(3, 5)
        lobes = []
        for i in range(n):
            t = (i + 0.5) / n
            r = h * gg.uniform(0.45, 0.62) * (0.75 + 0.25 * math.sin(math.pi * t))
            lobes.append((cx - w / 2 + w * t + gg.uniform(-4, 4), base - r * gg.uniform(0.9, 1.25), r))
        for (lx, ly, r) in lobes:
            s.p(blob(lx, ly, r * 1.15, r, gg, n=8, jitter=0.12), c["tree_sh"])
        s.p(path([(cx - w / 2 - 2, base + (40 if under else 4)), (cx - w / 2, lobes[0][1]), (cx + w / 2, lobes[-1][1]),
                  (cx + w / 2 + 2, base + (40 if under else 4))]), c["tree_sh"])
        for (lx, ly, r) in lobes:
            s.p(blob(lx + lt * r * 0.3, ly - r * 0.25, r * 0.75, r * 0.6, gg, n=7, jitter=0.14), c["tree"])

    # the park's wooded foot behind the town: an uneven dark woodland edge (never a ruled band), a few stands
    wood = [(-30, 650)] + [(x, 650 + 10 * math.sin(x / 90.0) + 6 * math.sin(x / 37.0 + 1)) for x in range(0, 1700, 40)]
    s.p(smooth_path(wood, close=False) + " L1700,1040 L-30,1040 Z", c["tree_sh"])
    for (tx_, tw_, th_, sd_) in [(60, 220, 40, 41), (1300, 260, 40, 43)]:
        tree_mass(tx_, 662, tw_, th_, sd_)
    # Holyrood Palace (grey stone, round corner towers with conical caps), left of centre
    px0, py0 = 300, 670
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
    dx0, dy0 = 820, 664
    s.p(path([(dx0 - 90, dy0), (dx0 - 70, dy0 - 18), (dx0 - 45, dy0 - 10), (dx0 - 20, dy0 - 26), (dx0 + 5, dy0 - 12),
              (dx0 + 30, dy0 - 28), (dx0 + 55, dy0 - 12), (dx0 + 80, dy0 - 20), (dx0 + 96, dy0)]), c["white"])
    s.p(path([(dx0 + 30, dy0 - 28), (dx0 + 55, dy0 - 12), (dx0 + 80, dy0 - 20), (dx0 + 96, dy0), (dx0 + 30, dy0)])
        if lit_left else path([(dx0 - 90, dy0), (dx0 - 70, dy0 - 18), (dx0 - 45, dy0 - 10), (dx0 - 45, dy0)]), c["white_sh"])
    for mx in (-70, -20, 30, 80):
        s.rect(dx0 + mx - 1.3, dy0 - 40, 2.6, 22, c["rail"])

    # ---------------------------------------------------------------- the Old Town grown on tiers
    P = c["P"]

    def tenement(x, y, w, h, g, crow, front_ink, wins=True):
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
            # (the side plane's own roof piece made slivers: the side wall ends at the eave)
            if w >= 40 and int(x) % 2 == 0:
                chims += [(x + w - 1 - w * 0.2, top - rh, w * 0.2)]
        for (cx_, cy_, cw) in (chims if wins else []):
            cw = max(cw, galib.GRAIN_D * 1.4)
            chh = max(galib.GRAIN_D * 1.4, w * 0.2)
            s.rect(cx_, cy_ - chh, cw, chh + 2, c["stone_mid"])
            s.rect(cx_ + (cw * 0.5 if lit_left else 0), cy_ - chh, cw * 0.5, chh + 2, c["stone_dk"])
            for q in range(0):
                s.rect(cx_ + cw * (0.15 + 0.45 * q), cy_ - chh - 3.2, max(galib.ACCENT_D, cw * 0.25), 3.2, c["chimney"])
        # windows: one dash per bay per storey
        sto = 2
        bays = 2
        ww = max(galib.GRAIN_D * 1.3, w * 0.13)
        wh = ww * 1.6
        if wins and (c["lit"] or g.random() < 0.55):
            for r in range(sto):
                yy = top + h * (r + 0.3) / sto
                xs_ = [x + w * (q + 0.5) / bays - ww / 2 for q in range(bays)]
                galib._wins(s, P, xs_, yy, ww, wh, P.night, g)

    def tier(y, x0, x1, wr, hr, seed, gaps, crow_share=0.35, spire=None, wins=True, kmax=5, win_share=1.0):
        g = random.Random(seed)
        x = x0
        items = []
        while x < x1:
            if any(a <= x <= b for a, b in gaps):
                b = [bb for aa, bb in gaps if aa <= x <= bb][0]
                x = b + 0.5
                continue
            # a cluster of 2-kmax tenements of different heights, then a close (gap)
            k = g.randint(2, kmax)
            for _ in range(k):
                w = g.uniform(*wr)
                h = g.uniform(*hr)
                items.append((x, w, h, g.random() < crow_share, g.random()))
                x += w + g.uniform(-1, 1.5)
                if x >= x1:
                    break
            x += g.uniform(wr[0] * 0.4, wr[0] * 0.9)
        for (xx, w, h, crow, r) in items:
            if spire and xx <= spire[0] <= xx + w:
                continue
            tenement(xx, y + g.uniform(-3, 3), w, h, g, crow, c["stone"] if r < 0.6 else c["stone_mid"],
                     wins=wins and r < win_share)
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

    tier(730, 380, 1560, (130, 180), (32, 44), 7, gaps=[(690, 740), (1150, 1200)], crow_share=0.0,
         spire=(1010, 24, 96), wins=bool(c["lit"]), win_share=0.6, kmax=2)
    tree_mass(715, 726, 80, 36, 31)
    tree_mass(1175, 726, 70, 32, 32)
    # the near tier: a few big tenement masses, windows on a handful only (c4: the town is a calm band); at night
    # more of the near houses are lit (STYLE.md 10)
    ws = 0.85 if c["lit"] else 0.35
    tier(812, -20, 470, (100, 136), (52, 70), 9, gaps=[(180, 230)], crow_share=0.4, win_share=ws, kmax=3)
    tree_mass(650, 812, 220, 50, 36)
    tier(816, 840, 1340, (100, 136), (50, 66), 10, gaps=[(1060, 1110)], crow_share=0.4, win_share=ws, kmax=3)
    tree_mass(205, 812, 60, 42, 37)
    tree_mass(1085, 816, 60, 42, 38)

    # ---------------------------------------------------------------- foreground: Calton Hill's own slope with
    # gorse and its gravel path, a short stretch of Regent Road's parapet (people leaning on it), the Burns
    # Monument, a sycamore at the right edge
    ground = [(-30, 842), (300, 850), (700, 846), (1100, 852), (1650, 838)]
    s.p(smooth_path(ground, close=False) + " L1650,1040 L-30,1040 Z", c["grass_mid"] if mode == "night" else c["grass_sh"])
    tree_mass(560, 852, 260, 50, 39, under=False)
    tree_mass(1060, 856, 230, 46, 40, under=False)
    s.p(smooth_path([(-30, 900), (400, 886), (800, 894), (1200, 884), (1650, 896)], close=False)
        + " L1650,1040 L-30,1040 Z", c["grass"] if mode == "night" else c["grass_mid"])
    # the gravel path curving down the slope toward the viewer
    s.p(smooth_path([(780, 892), (860, 890), (900, 940), (960, 1040), (820, 1040), (800, 960), (760, 900)]), c["road"])
    # the parapet: a short coped stretch stepping down once, people leaning on it
    for (a, b, top) in [(560, 860, 862), (860, 1250, 872)]:
        s.rect(a, top, b - a, 30, c["parapet"])
        s.rect(a - 4, top - 6, b - a + 8, 8, c["parapet_sh"])
        s.rect(a, top + 22, b - a, 8, c["parapet_sh"])
    if c["lit"]:
        mopen(s, "lights", "lights")
        for lx in (600, 1210):
            galib.glow(s, lx, 812, 40, c["lit"], 0.3, steps=2)
        mclose(s)
    for lx in (600, 1210):  # two cast-iron street lamps on the parapet
        s.rect(lx - 2, 812, 4, 52, c["rail"])
        s.p(path([(lx - 7, 812), (lx + 7, 812), (lx + 4, 798), (lx - 4, 798)]), c["lit"] or c["rail"])
    # gorse in flower on Calton Hill's slope (left corner and right, under the sycamore)
    gorse(-40, 940, 250, 54, 21, -0.05)
    gorse(1290, 948, 330, 58, 22, 0.03)
    gorse(400, 980, 150, 40, 23, 0.0)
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
    # people at the parapet looking at the hill, a walker with a dog coming up the path
    for k, (hx, hy, sc) in enumerate([(700, 902, 1.0), (730, 902, 0.95), (1180, 912, 1.05), (880, 960, 1.25)]):
        col = c["person"][k % 3]
        s.p(path([(hx - 8 * sc, hy), (hx - 6 * sc, hy - 40 * sc), (hx + 6 * sc, hy - 40 * sc), (hx + 8 * sc, hy)]), col)
        s.circle(hx, hy - 46 * sc, 6 * sc, c["skin"])
    with galib.mark(s, "dog", "people"):
        dx_, dy_ = 916, 962
        s.p(path([(dx_, dy_ - 14), (dx_ + 24, dy_ - 15), (dx_ + 30, dy_ - 22), (dx_ + 36, dy_ - 20), (dx_ + 33, dy_ - 12),
                  (dx_ + 26, dy_ - 9), (dx_ + 26, dy_), (dx_ + 21, dy_), (dx_ + 20, dy_ - 8), (dx_ + 6, dy_ - 8),
                  (dx_ + 5, dy_), (dx_, dy_), (dx_ - 1, dy_ - 9), (dx_ - 8, dy_ - 18)]), c["rail"])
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
PEAK_ID = "arthurs-seat"

if __name__ == "__main__":
    if "GA_OUT" not in os.environ:
        sys.exit("export GA_OUT=<night>/renders/golden-age first")
    galib.render_set(build, "arthurs-seat", hours=("noon", "night"), wall_mode="dusk", layers=True)
