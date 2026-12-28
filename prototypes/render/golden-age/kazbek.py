"""Kazbek (Mqinvartsveri) above Stepantsminda, Georgia, as a golden-age travel poster (night 2026-12-28, slot 3).

Run: export GA_OUT=/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age
     nice uv run --with numpy --with pillow --with skia-python python kazbek.py
References: references/kazbek/ref-1 (the view: green ridges layered into haze, the Gergeti Trinity Church alone on
its grassy ridge above a dark pine band, Stepantsminda/Gergeti in the valley, the Terek braiding at the right, Kazbek's
cone at upper right), ref-3 (red-brown andesite rock and snow ribs on the cone, the summit block), ref-5 (tin roofs in
red, green, blue and silver), notes.md (July: snow from the summit to ~3,800 m with dark rock ribs; the midday cloud
belt on the lower flanks; cattle on the meadows and the road; Caucasian birch). _culture/notes.md: Gergeti Trinity
Church (grey stone, conical drum roof, separate bell tower), the Georgian flag (white, red cross, four crosses),
4x4s on the church road.
Built on galib (palette ramps, snow_edge, cliff_face, settlement, quadruped, vary) per STYLE.md; moving parts marked:
clouds, birds, flag, lights, stars, jeep, cows.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import galib as g  # noqa: E402

g.species("caucasian-pine", g.conifer, "conifer", w=0.34, tiers=3)
from poster import smooth_path, blob  # noqa: E402

PEAK = "kazbek"
SX, SY = 1000.0, 150.0
# skyline hand-traced from ref-1 (summit at 62 % of the width; the ragged left shoulder, the long icy right ridge)
PROFILE = [(520, 560), (640, 470), (740, 392), (820, 318), (880, 262), (930, 214), (968, 172), (1000, 150),
           (1032, 156), (1070, 186), (1120, 222), (1170, 246), (1220, 262), (1262, 256), (1300, 276), (1380, 318),
           (1470, 364), (1560, 404), (1640, 440)]
FLAG = "georgia"

_DAY = dict(rock=g.ramp_from("#8a5a4e", spread=0.5), tin=["#c8ccd0", "#a0a6b0", "#7a8090", "#5a6070"])
OVER = {
    "noon": _DAY,
    "night": {},
    "dusk": dict(rock=[g.mix(c_, "#b0506a", 0.2) for c_ in _DAY["rock"]]),
    "dawn": dict(rock=[g.mix(c_, "#b0506a", 0.25) for c_ in _DAY["rock"]]),
}


def top(x):
    for (xa, ya), (xb, yb) in zip(PROFILE, PROFILE[1:]):
        if xa <= x <= xb:
            t = (x - xa) / (xb - xa)
            return ya + (yb - ya) * (0.5 - 0.5 * math.cos(math.pi * t))
    return PROFILE[0][1] if x < PROFILE[0][0] else PROFILE[-1][1]


def snow_depth(x):
    # July: white from the summit down to ~3,800 m; the right ridge keeps its ice longer (north-facing)
    d = x - SX
    k = 230.0 if d < 0 else 380.0
    return max(0.0, 180 * math.exp(-(abs(d) / k) ** 1.7) - 8)


def ridge(seed, y0, amp, period, phase=0.0):
    rg = random.Random(seed)
    bumps = [(rg.uniform(-1, 1), rg.uniform(0.5, 1.5)) for _ in range(4)]

    def f(x):
        return y0 + amp * math.sin(x / period + phase) + sum(a * 14 * math.sin(x / (period * b * 0.37) + i)
                                                               for i, (a, b) in enumerate(bumps))
    return f


def build(mode, W, H):
    P = g.palette(mode, **OVER[mode])
    s = g.Svg(W, H)
    lt = -1 if P["light"] == "left" else 1
    night = P.night
    g.sky(s, P, horizon=700)
    moon = (520, 170)
    if night:
        g.night_sky(s, P, seed=11, n=170, ymax=470, moon_xy=moon,
                    avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 90 or y > top(x) - 10
                    or (x < 640 and y < 330 and int(x * 7 + y) % 3 != 0))
    else:
        g.cloud(s, P, 790, 88, 200, 44, seed=4, name="cloud-west", light=lt)  # c5: out of the title box
        g.cloud(s, P, 1430, 110, 150, 34, seed=9, name="cloud-east", light=lt)

    # ---- the far snowy massif at the left (Ortsveri / Sabertse): pale, low contrast, under the hero
    far_top = ridge(3, 480, 16, 120)
    far = [(x, far_top(x) - 70 * math.exp(-((x - 300) / 90.0) ** 2) - 44 * math.exp(-((x - 560) / 70.0) ** 2))
           for x in range(-10, 760, 8)]
    s.p(g.path(far + [(760, 700), (-10, 700)]), P.ink("far", 1))
    s.p(g.path([(x, y - 2) for x, y in far] + [(x, y + 30 + 12 * math.sin(x / 41.0)) for x, y in far[::-1]]),
        P.ink("snow", 1))

    # ---- Kazbek: red-brown andesite body cut into facets, the calm snow mantle, its shade plane
    sky_line = [(x, top(x)) for x in range(500, 1650, 4)]
    hero = sky_line + [(1650, 720), (500, 720)]
    s.p(g.path(hero), P.ink("rock", 1))
    hc = s.clip(g.path(hero))
    s.add(f'<g clip-path="url(#{hc})">')
    g.cliff_face(s, top, 560, 1640, lambda x: 720, P.ink("rock", 1), P.ink("rock", 2), seed=5, light=lt, n=6,
                 dip=0.12, beds=2)
    cap = g.snow_edge(s, top, 600, 1640, snow_depth, P.ink("snow", 0), seed=3, lobe=(80, 150), maxamp=24)
    cc = s.clip(g.path(cap))
    s.add(f'<g clip-path="url(#{cc})">')
    # the shaded side of the cone (away from the light), one broad plane with a zigzag terminator
    if lt < 0:
        term = [(SX + 4, SY - 6), (SX + 22, SY + 60), (SX + 14, SY + 120), (SX + 46, SY + 190), (SX + 40, SY + 260),
                (SX + 90, 720), (1700, 720), (1700, 80)]
    else:
        term = [(SX - 4, SY - 6), (SX - 22, SY + 60), (SX - 14, SY + 120), (SX - 46, SY + 190), (SX - 40, SY + 260),
                (SX - 90, 720), (400, 720), (400, 80)]
    s.p(g.path(term), P.ink("snow", 2))
    # (c3: rock ribs drawn as bands down the snow read as hanging posts: the rock shows below the mantle instead)
    s.add("</g>")
    s.add("</g>")

    # ---- the midday cloud belt on the lower flanks (marked; one belt edge to edge, foot hidden by the ridges)
    if not night:
        g.belt(s, P, 524, x0=-60, x1=1660, h=34, seed=5, light=lt, fill_to=600, name="flank-belt")

    # ---- green ridges layered into haze (ref-1): three overlapping ridges, lit and shaded folds
    for i, (y0, amp, per, ramp_step, seed) in enumerate([(560, 26, 160, 0, 21), (628, 30, 190, 1, 22)]):
        f = ridge(seed, y0, amp, per, i)
        pts = [(x, f(x)) for x in range(-10, 1620, 8)]
        col = g.mix(P.ink("hill", ramp_step), P.ink("far", 1), (0.8 if night else 0.45) - 0.2 * i)  # night: moonlit haze step
        s.p(g.path(pts + [(1620, 1030), (-10, 1030)]), col)

    # ---- the valley floor (Terek, grey and braided) behind the church ridge's right foot
    vf = [(x, 790 + 0.035 * (x - 900)) for x in range(600, 1640, 20)]
    s.p(g.path(vf + [(1640, 1030), (600, 1030)]), P.ink("meadow", 1))
    river = [(1180, 800), (1300, 812), (1420, 836), (1520, 856), (1640, 868)]
    s.p(smooth_path(river + [(1640, 898), (1510, 884), (1410, 862), (1290, 830), (1180, 808)]),
        g.mix(P.ink("water", 0 if not night else 1), P.ink("stone", 1), 0.45))
    s.p(smooth_path([(1380, 846), (1450, 858), (1520, 870), (1470, 866), (1400, 856)]), P.ink("sand", 1))

    # the church ridge: a grassy crest left of centre with the dark pine plantation below it
    def cr(x):
        k = 0.00045 if x < 560 else 0.0009
        return 640 + k * (x - 560) ** 2 + 6 * math.sin(x / 70.0)
    crest = [(x, min(cr(x), 1030)) for x in range(-10, 1200, 6)]
    s.p(g.path(crest + [(1200, 1030), (-10, 1030)]), P.ink("hill", 0 if night else 1))
    rc = s.clip(g.path(crest + [(1200, 1030), (-10, 1030)]))
    s.add(f'<g clip-path="url(#{rc})">')
    sh = [(x, cr(x) + 4) for x in range(560, 1200, 8)]
    s.p(g.path(sh + [(1200, 1030), (700, 1030)]) if lt < 0 else
        g.path([(x, cr(x) + 4) for x in range(-10, 560, 8)] + [(560, 1030), (-10, 1030)]), P.ink("hill", 2))
    s.add("</g>")
    # c3 polish: the plantation's body hangs down the slope below the spire tips (forest_band only closes its foot
    # at the two ends), a ragged lower edge of tongues and clearings
    # c4 polish: the pine plantation as stands of individual Caucasian pines (lit and shaded halves) stepping down
    # the slope in a few groups with grass between, instead of one dark slab
    fr = random.Random(31)
    pines = []
    for (gx, gy, n) in [(420, 52, 5), (520, 70, 7), (640, 60, 6), (740, 96, 6), (600, 150, 5), (450, 140, 4),
                        (820, 150, 4)]:
        for _ in range(n):
            x = gx + fr.uniform(-46, 46)
            pines.append((cr(x) + gy + fr.uniform(-14, 14), x, fr.uniform(52, 84)))
    for (y, x, h) in sorted(pines):
        g.tree(s, P, "caucasian-pine", x, y, h, step=1 if y < cr(x) + 100 else 0)
    # Gergeti Trinity Church on the crest: grey stone, tall drum with conical roof, the separate bell tower
    cx, cy = 560, cr(560) + 2
    stone, stone_sh, slate = P.ink("stone", 1), P.ink("stone", 2), P.ink("stone", 3)
    s.rect(cx - 30, cy - 26, 60, 26, stone)
    s.rect(cx + (10 if lt < 0 else -30), cy - 26, 20, 26, stone_sh)
    s.p(g.path([(cx - 33, cy - 26), (cx + 33, cy - 26), (cx + 22, cy - 36), (cx - 22, cy - 36)]), slate)
    s.rect(cx - 9, cy - 64, 18, 30, stone)
    s.rect(cx + (0 if lt < 0 else -9), cy - 64, 9, 30, stone_sh)
    s.p(g.path([(cx - 11, cy - 64), (cx + 11, cy - 64), (cx, cy - 86)]), slate)
    bx = cx + 56
    s.rect(bx - 7, cy - 34, 14, 34, stone)
    s.rect(bx + (0 if lt < 0 else -7), cy - 34, 7, 34, stone_sh)
    s.p(g.path([(bx - 9, cy - 34), (bx + 9, cy - 34), (bx, cy - 48)]), slate)
    if night:
        s.rect(cx - 3, cy - 20, 6, 9, P["lamp"])

    # ---- Stepantsminda/Gergeti on the valley floor: plain stone houses with tin roofs in red, green, blue and
    # silver (ref-5), in clusters on two tiers thinning to lone roofs; an old stone tower at the edge
    lights = []
    vg = random.Random(9)
    for (ty_, x0_, x1_, w_) in [(826, 1010, 1420, 26), (868, 960, 1390, 32)]:
        x_ = x0_
        while x_ < x1_:
            n_ = vg.randint(2, 4)
            for _ in range(n_):
                rk = vg.choice(["roof", "roof", "tin", "conifer", "slate"])
                lights += g.building(s, P, "caucasus", x_, ty_ + vg.uniform(-3, 3), w_, seed=int(x_ * 3 + ty_),
                                     roofk=rk) or []
                x_ += w_ * vg.uniform(1.05, 1.3)
            x_ += w_ * vg.uniform(1.2, 2.6)
    tx, ty = 990, 842
    s.rect(tx - 11, ty - 92, 22, 92, P.ink("stone", 1))
    s.rect(tx + (0 if lt < 0 else -11), ty - 92, 11, 92, P.ink("stone", 2))
    s.p(g.path([(tx - 14, ty - 92), (tx + 14, ty - 92), (tx, ty - 118)]), P.ink("slate", 2))
    s.rect(tx - 3, ty - 76, 6, 9, P["lamp"] if night else P["win"])

    # ---- the near meadow: hay meadow, the jeep road with cows on it, haystacks, a crooked birch, the flag
    near = [(x, 900 - 0.04 * x + 7 * math.sin(x / 80.0)) for x in range(-10, 1620, 16)]
    s.p(g.path(near + [(1620, 1030), (-10, 1030)]), P.ink("meadow", 2))
    s.p(g.path([(x, y + 34 + 6 * math.sin(x / 50.0)) for x, y in near] + [(1620, 1030), (-10, 1030)]), P.ink("meadow", 3))
    road = [(-10, 968), (300, 954), (620, 944), (900, 930), (1200, 910), (1450, 896), (1620, 890)]
    s.p(smooth_path(road + [(1620, 900), (1450, 910), (1200, 930), (900, 954), (620, 970), (300, 982), (-10, 996)]),
        P.ink("earth", 1))
    # haystacks (conical, after the August mowing) with a lit side
    if not night:  # c5: mown hay windrows of varied length along the meadow slope (audit-c4: circle sausages)
        fl = random.Random(77)
        for k in range(6):
            fx_ = fl.uniform(80, 1400)
            fy_ = 936 - 0.045 * fx_ + fl.uniform(-10, 0)
            L = fl.uniform(50, 120)
            sl = -0.045
            s.p(g.path([(fx_ - L / 2, fy_ - sl * L / 2 + 3), (fx_ - L * 0.3, fy_ - sl * L * 0.3 - 3.5),
                        (fx_ + L * 0.35, fy_ + sl * L * 0.35 - 4), (fx_ + L / 2, fy_ + sl * L / 2 + 2),
                        (fx_, fy_ + 4)]), P.ink("thatch", 1))
    for k, (hx, hy, hh) in enumerate([(150, 930, 64), (250, 926, 50), (1460, 884, 56)]):
        v = g.vary(k + 30)
        hh *= v["k"]
        s.p(smooth_path([(hx - hh * 0.55, hy), (hx - hh * 0.4, hy - hh * 0.6), (hx, hy - hh), (hx + hh * 0.4, hy - hh * 0.6),
                         (hx + hh * 0.55, hy)]), P.ink("thatch", 1))
        s.p(g.path([(hx, hy - hh), (hx + hh * 0.4 * -lt, hy - hh * 0.6), (hx + hh * 0.55 * -lt, hy), (hx, hy)]),
            P.ink("thatch", 2))
    with g.mark(s, "cows", "animals"):
        for k, (qx, qy, sc, fc) in enumerate([(560, 966, 36, 1), (660, 958, 32, -1), (770, 952, 38, 1)]):
            v = g.vary(k + 50)
            g.quadruped(s, P, qx, qy, sc * v["k"], P.ink("wood", 2) if k != 1 else P.ink("earth", 3), "cow",
                        facing=fc, lit=P.ink("wood", 1))
    with g.mark(s, "jeep", "trains"):
        jx, jy = 1040, 924
        s.rect(jx - 28, jy - 18, 56, 14, P.ink("tin", 1))
        s.rect(jx - 18, jy - 28, 34, 12, P.ink("tin", 1))
        s.rect(jx - 14, jy - 25, 12, 7, P["win"])
        s.rect(jx + 0, jy - 25, 12, 7, P["win"])
        s.circle(jx - 16, jy - 3, 6, P.deep("rock"))
        s.circle(jx + 16, jy - 3, 6, P.deep("rock"))
    g.person(s, P, 492, 970, 46, coat=None if not night else P.ink("wood", 1), light=lt)
    # a crooked Caucasian birch framing the right edge
    bx_, by_ = 1530, 990
    s.p(g.path([(bx_ - 9, by_), (bx_ + 9, by_), (bx_ + 2, by_ - 120), (bx_ + 26, by_ - 230), (bx_ + 18, by_ - 232),
                (bx_ - 8, by_ - 130)]), P.ink("wall", 0) if not night else P.ink("wall", 2))
    gg = random.Random(14)
    for (dx, dy, r) in [(-60, -250, 54), (10, -300, 62), (80, -250, 56), (-10, -210, 44), (110, -320, 40)]:
        d = blob(bx_ + dx, by_ + dy, r * 1.15, r * 0.9, gg, n=9, jitter=0.15)
        s.p(d, P.ink("broadleaf", 2))
        cid = s.clip(d)
        s.add(f'<g clip-path="url(#{cid})">')
        s.p(blob(bx_ + dx + lt * r * 0.3, by_ + dy - r * 0.3, r * 0.85, r * 0.7, gg, n=8, jitter=0.15),
            P.ink("broadleaf", 1))
        s.add("</g>")
    # the Georgian flag (white, red St George's cross, four small crosses) on a pole by the road
    with g.mark(s, "flag", "flags"):
        fx, fy = 360, 840
        s.rect(fx - 2, fy, 4, 110, P.deep("rock"))
        fw, fh = 66, 44
        s.rect(fx + 2, fy, fw, fh, P["flag_white"])
        s.rect(fx + 2 + fw / 2 - 5, fy, 10, fh, P["flag_red"])
        s.rect(fx + 2, fy + fh / 2 - 5, fw, 10, P["flag_red"])
        for (qx, qy) in [(fx + 2 + fw * 0.25, fy + fh * 0.25), (fx + 2 + fw * 0.75, fy + fh * 0.25),
                         (fx + 2 + fw * 0.25, fy + fh * 0.75), (fx + 2 + fw * 0.75, fy + fh * 0.75)]:
            s.rect(qx - 5, qy - 1.6, 10, 3.2, P["flag_red"])
            s.rect(qx - 1.6, qy - 5, 3.2, 10, P["flag_red"])
    g.birds(s, P, [(760, 300), (796, 286), (826, 304)] if not night else [], name="vultures")
    if night:
        with g.mark(s, "lamps", "lights"):
            for x, y in [(1110, 818), (1262, 860), (1030, 862)]:
                g.lamp(s, P, x, y)
        g.headlamps(s, P, [(SX - 50, SY + 150), (SX - 60, SY + 176)])
    return s.text()


if __name__ == "__main__":
    if not os.environ.get("GA_OUT"):
        sys.exit("export GA_OUT=/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age first")
    g.render_set(build, PEAK, hours=("noon", "night", "dusk"), wall_mode="noon", layers=True)
