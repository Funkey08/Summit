"""Hallasan (1,947 m, Jeju, Korea) from the Sangumburi crater rim, as a golden-age travel poster (galib + STYLE.md).

Run: export GA_OUT=/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age
     nice uv run --with numpy --with pillow --with skia-python python hallasan.py
References (references/hallasan/): notes.md (view az 238 from Sangumburi, 16.9 km; the broadest, lowest-angle
peak of the set: a shield whose slopes run 5-10 deg until a small rocky summit dome with a level crest, the
Baengnokdam crater rim, a little cliff at one end); ref-1 (winter: the long low dome with a snow-dusted summit
crest over a band of black pines); ref-3 (Sangumburi's rim: silver grass, a wooden post fence, basalt stone walls,
round grassy oreum on the horizon); _culture/notes.md (bat-dam black basalt field walls, oreum, cedar windbreak
blocks, Jeju horses, dol hareubang, choga thatched houses with rope-netted roofs, tangerine orchards, camellia,
silver grass; NO village in this view, so only one farmstead).
The low peak stays the hero: the shield is scaled about its summit (x and y by one factor) and the foreground rim
is brought up and near. Moving elements are marked: cloud, birds, silver-grass, horses, smoke, lights, stars.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import galib as g  # noqa: E402

PEAK = "hallasan"
SX, SY = 1000, 250          # summit (Baengnokdam's rim) at 62 % of the width


def top(x):
    """A convex shield (slopes 5-10 deg, flank bulging), then the small flat-topped summit dome with a level crest
    and a little cliff at its right (south-west) end (ref-1, ref-2, notes). Hand-built, not the data ridge."""
    u = (x - 1000) / 980.0
    y = 600 - 268 * max(0.0, 1 - u * u) ** 0.9
    d = (x - 990) / 120.0                            # the summit dome: flat top, steeper sides
    if abs(d) < 1:
        y -= 74 * (1 - abs(d) ** 3.2) ** 1.4
    if 1040 < x < 1110:                              # the small cliff at the right end of the crest
        y += 10 * math.sin(math.pi * (x - 1040) / 70.0)
    if 950 < x < 1030:                               # the crater rim: a shallow notch in the level crest
        y += 3 * math.sin(math.pi * (x - 950) / 80.0)
    return y


# Jeju's own colours (culture notes): basalt black, silver grass, tangerine orange, cedar dark green, sasa sage
OVER = {
    "noon": dict(sky=["#2a5aa8", "#5a8ecc", "#a4c4e0", "#e6ece8"], hill=["#9aac70", "#7a9258", "#56704a", "#3e5440"],
                 meadow=["#d8cc9a", "#c0ae74", "#97884e", "#6e6440"], stone=["#6a6864", "#4a4846", "#34322f", "#24221f"],
                 far=["#b8c6d4", "#9cb0c4", "#8498b4"]),
    "night": dict(stone=["#2e3058", "#22244a", "#181a3a", "#10122e"]),
    "dawn": dict(stone=["#6a5460", "#4a3c4c", "#342a3c", "#241e30"]),
    "dusk": dict(stone=["#6e5458", "#4e3c46", "#382a38", "#281e2c"]),
}
SASA = {"noon": ["#aab48a", "#8a9a72", "#6a7c60"], "night": ["#3a4070", "#2c3260", "#222850"],
        "dawn": ["#b0928e", "#8a7484", "#6a5a74"], "dusk": ["#b4927e", "#8e7276", "#6c5868"]}
ORANGE = {"noon": "#f08a24", "night": "#4a3a50", "dawn": "#e88a4a", "dusk": "#f0903a"}
CAMELLIA = {"noon": "#d0283a", "night": "#3a2040", "dawn": "#c8384a", "dusk": "#d03a3a"}


def build(mode, W, H):
    P = g.palette(mode, **OVER[mode])
    s = g.Svg(W, H)
    lt = -1 if P["light"] == "left" else 1
    night = P.night
    g.sky(s, P, horizon=640)
    mx, my = 1390, 150
    if night:
        g.night_sky(s, P, seed=21, n=210, ymax=520, avoid=lambda x, y: math.hypot(x - mx, y - my) < 90 or y > top(x) - 10)
        for rr, a in ():  # c4: no stepped rings round the moon
            s.circle(mx, my, rr, P["moon"], f'fill-opacity="{a}"')
        g.moon(s, P, mx, my, 32, crescent=False, halo=False)
    else:
        g.cloud(s, P, 1360, 168, 230, 56, 7, "cloud", light=lt, tone=1)

    # ---- the shield: forest skirt, pale sasa slopes, the rocky summit dome with a calm snow-dusted crest
    sky_line = [(x, top(x)) for x in range(-10, 1621, 6)]
    s.p(g.path(sky_line + [(1620, 760), (-10, 760)]), SASA[mode][0])
    hc = s.clip(g.path(sky_line + [(1620, 760), (-10, 760)]))
    s.add(f'<g clip-path="url(#{hc})">')
    # broad shade: the shield's far flank turned from the light as ONE face with a stepped (spur) edge, plus two
    # long low spur shadows on the lit flank (no ray wedges)
    sd = -lt  # +1: shade on the right
    edge = [(SX + sd * 40, top(SX + sd * 40))]
    for k, (dx, dy) in enumerate([(70, 330), (110, 380), (90, 430), (150, 480), (130, 540), (190, 600), (240, 660)]):
        edge.append((SX + sd * dx, dy))
    face = edge + [(SX + sd * 2000, 700), (SX + sd * 2000, top(SX + sd * 2000))] + \
        [(x, top(x)) for x in (range(int(SX + sd * 40), 1621, 8) if sd > 0 else range(int(SX + sd * 40), -11, -8))]
    s.p(g.path(face), SASA[mode][1])
    for (x0, y0, x1, y1, w) in []:  # lit-flank spur shadows dropped: they read as ruled stripes
        xx0, xx1 = (x0, x1) if sd > 0 else (2 * SX - x0, 2 * SX - x1)
        s.p(g.path([(xx0, y0), (xx0 + w * 0.4 * sd, y0 + 4), (xx1 + w * sd, y1), (xx1, y1)]), SASA[mode][1])
    # the summit dome: grey trachyte showing under a calm snow-dusted crest (ref-1), a small dark cliff at the
    # right end of the crest
    # the dome's rock: only the small dark cliff at the right end of the crest (a grey band under the snow read as a hat)
    s.p(g.path([(1040, top(1040)), (1060, top(1060)), (1080, top(1080)), (1100, top(1100)), (1120, top(1120)), (1120, top(1120) + 24),
                (1080, top(1080) + 30), (1052, top(1052) + 20)]), P.ink("stone", 2))
    snow = g.snow_cap(s, top, 780, 1200, lambda x: (12 + 30 * math.exp(-((x - 975) / 90.0) ** 2)) * max(0.05, min(1.0, (x - 780) / 110.0, (1200 - x) / 110.0)), P.ink("snow", 0), seed=5,
                      tongue=(4, 12), width=(26, 50), gap=(30, 48))
    sc = s.clip(g.path(snow))
    s.add(f'<g clip-path="url(#{sc})">')
    s.p(g.path([(SX + sd * 30, 240), (SX + sd * 80, 240), (SX + sd * 90, 330), (SX + sd * 40, 330)]), P.ink("snow", 1))
    s.add("</g>")
    # the forest skirt (Korean fir and broadleaf above the cedar belt): a dark band with a ragged crown top
    edge = []
    gr = random.Random(3)
    for x in range(-10, 1621, 12):
        edge.append((x, max(top(x) + 18, 528 + 0.00008 * (x - 980) ** 2 + gr.uniform(-5, 5) - (8 if (x // 12) % 4 == 0 else 0))))
    s.p(g.path(edge + [(1620, 760), (-10, 760)]), P.ink("hill", 2))
    s.add("</g>")

    # ---- the oreum field: round grassy/wooded cinder cones on the tableland, a dozen sizes (ref-3, ref-5)
    s.p(g.smooth_path([(-10, 612), (400, 600), (800, 606), (1200, 598), (1620, 604), (1620, 1040), (-10, 1040)]), P.ink("hill", 1))
    oreum = [(120, 612, 150, 44, 2), (420, 606, 90, 28, 1), (690, 616, 120, 36, 1), (1290, 606, 160, 50, 2),
             (1520, 612, 110, 34, 1), (930, 618, 70, 20, 1)]
    for (ox, oy, ow, oh, ramp) in oreum:
        prof = lambda u: oy - oh * max(0.0, 1 - u * u) ** 0.7  # noqa: E731
        pts = [(ox - ow, oy + 6)] + [(ox + ow * u, prof(u)) for u in [i / 10 - 1 for i in range(1, 20)]] + [(ox + ow, oy + 6)]
        s.p(g.smooth_path(pts), P.ink("hill", 0 if ramp == 2 else 1) if not night else P.ink("hill", 1))
        # the shade half: from the dome's top down the far side to its foot, inner edge a gentle curve
        sh = [(ox + ow * 0.1 * sd, prof(0.1))] + [(ox + sd * ow * u, prof(u)) for u in [i / 10 for i in range(2, 11)]] + \
             [(ox + sd * ow, oy + 6), (ox + sd * ow * 0.35, oy + 6), (ox + sd * ow * 0.2, prof(0.2) + oh * 0.5)]
        s.p(g.path(sh), P.ink("hill", 2))
    # cedar windbreak blocks: dark rectangles with crown-toothed tops (neatly edged plantations, ref-4)
    gc = random.Random(9)
    for (bx, by, bw, bh) in []:  # c4: cedar windbreak combs dropped (an even sawtooth; minor element)
        tp = [(bx, by)]
        x = bx
        while x < bx + bw:
            tp += [(x + 6, by - bh - gc.uniform(0, 6)), (x + 12, by - bh + 3)]
            x += 12
        s.p(g.path(tp + [(bx + bw, by + 4), (bx, by + 4)]), P.ink("conifer", 2))
        s.p(g.path([(bx + bw * 0.62, by - bh + 2), (bx + bw, by - bh + 2), (bx + bw, by + 4), (bx + bw * 0.62, by + 4)]), P.ink("conifer", 3))

    # ---- the pastures: fields in perspective lanes enclosed by black basalt walls (bat-dam)
    fields = [P.ink("meadow", 1), P.ink("hill", 0), P.ink("meadow", 2), P.ink("hill", 1), P.ink("meadow", 0)]
    rows = [652, 690, 800]  # c4: two broad rows of plots instead of four thin ones (calmer, broader pattern)
    gw = random.Random(17)
    vx = 1000  # field walls running toward the viewer converge on the peak's foot (perspective lanes)
    for ri in range(len(rows) - 1):
        y0, y1 = rows[ri], rows[ri + 1]
        x = -10 - (ri * 37) % 90
        k = ri * 2
        while x < 1620:
            w = (240 + (k * 53) % 180) * (1 + ri * 0.4)
            xb0 = vx + (x - vx) * (1 + (y1 - y0) / 260)
            xb1 = vx + (x + w - vx) * (1 + (y1 - y0) / 260)
            dy0, dy1 = gw.uniform(-3, 3), gw.uniform(-3, 3)
            if gw.random() < 0.75:  # most plots are fields; some are left as the plain's own green
                s.p(g.path([(x, y0 + dy0), (x + w, y0 + dy1), (xb1, y1), (xb0, y1)]), fields[k % len(fields)])
            th = 4.0 + ri * 1.0
            if gw.random() < 0.8 and abs(x + w - vx) < 640:  # black basalt walls along some plot sides, never one ruled line across
                s.p(g.path([(x + w - th / 2, y0 + dy1), (x + w + th / 2, y0 + dy1), (xb1 + th / 2, y1), (xb1 - th / 2, y1)]), P.ink("stone", 2))
            if gw.random() < 0.6 and ri < len(rows) - 2:  # c4: no bottom wall on the last row (read as one ruled rule)
                s.p(g.path([(xb0, y1 - th), (xb1, y1 - th), (xb1, y1 + 0.5), (xb0, y1 + 0.5)]), P.ink("stone", 2))
            x += w
            k += 1
    # a tangerine orchard (gamgyul) in its walled plot: rows of round dark trees hung with orange fruit
    # c4: painted as two broad hedge rows, each ONE orange band of fruit over a dark row edge (the old dozens of
    # fruit dots read as a too-fine polka-dot field)
    for r_, y in enumerate((748, 784)):
        rr = 12 + r_ * 4
        xs = list(range(1080 + r_ * 10, 1380, int(rr * 2.2)))
        crown = [(xs[0] - rr, y)]
        for x in xs:  # one hedge row of touching crowns
            crown += [(x - rr * 0.7, y - rr * 1.5), (x, y - rr * 2.0), (x + rr * 0.7, y - rr * 1.5)]
        crown += [(xs[-1] + rr, y)]
        s.p(g.smooth_path(crown), ORANGE[mode])   # the fruit-hung crowns: one orange band per row
        s.p(g.path([(xs[0] - rr, y), (xs[0] - rr * 0.8, y - rr * 0.7), (xs[-1] + rr * 0.8, y - rr * 0.7), (xs[-1] + rr, y)]),
            P.ink("broadleaf", 3))                # the darker row edge (leaves in shade at the foot of the row)
    pass
    # Jeju horses (small, chestnut) on the pasture -- marked: they graze/move
    with g.mark(s, "horses", "animals"):
        for (hx, hy, hs, f) in []:  # c4: the small mid-field horses dropped (the near mare and foal remain)
            g.quadruped(s, P, hx, hy, hs, P.ink("wood", 1) if not night else P.ink("wood", 2), "horse", facing=f,
                        lit=P.ink("earth", 1) if not night else P.ink("wall", 2))
    # one farmstead: two choga thatched houses (rope-netted round roofs) in a black stone yard wall, smoke
    lights = []
    for (hx, hy, hw) in [(300, 800, 92), (418, 792, 74)]:
        hh = hw * 0.32
        s.p(g.path([(hx - hw / 2, hy), (hx - hw / 2, hy - hh), (hx + hw / 2, hy - hh), (hx + hw / 2, hy)]), P.ink("stone", 1))
        s.p(g.path([(hx + hw * 0.18, hy - hh), (hx + hw / 2, hy - hh), (hx + hw / 2, hy), (hx + hw * 0.18, hy)]), P.ink("stone", 2))
        for dx in (-0.3, -0.05):
            s.rect(hx + hw * dx, hy - hh * 0.75, hw * 0.12, hh * 0.75, P["win"] if not night else P.ink("wood", 2))
            if night:
                s.rect(hx + hw * dx + 2, hy - hh * 0.7, hw * 0.12 - 4, hh * 0.45, P["lamp"])
                lights.append((hx + hw * dx + hw * 0.06, hy - hh * 0.4))
        roof = [(hx - hw * 0.6, hy - hh + 2), (hx - hw * 0.52, hy - hh - hw * 0.2), (hx - hw * 0.2, hy - hh - hw * 0.3),
                (hx + hw * 0.2, hy - hh - hw * 0.3), (hx + hw * 0.52, hy - hh - hw * 0.2), (hx + hw * 0.6, hy - hh + 2)]
        s.p(g.smooth_path(roof), P.ink("thatch", 1))
        s.p(g.smooth_path([(hx + hw * 0.05, hy - hh - hw * 0.3), (hx + hw * 0.2, hy - hh - hw * 0.3), (hx + hw * 0.52, hy - hh - hw * 0.2),
                           (hx + hw * 0.6, hy - hh + 2), (hx + hw * 0.1, hy - hh + 2)]), P.ink("thatch", 2))
        for k in range(1, 5):  # the rope net: a few darker lines over the roof
            xx = hx - hw * 0.5 + hw * k * 0.2
            s.p(g.path([(xx - 1.2, hy - hh - hw * 0.27), (xx + 1.2, hy - hh - hw * 0.27), (xx + 1.6 + (xx - hx) * 0.1, hy - hh + 1),
                        (xx - 1.6 + (xx - hx) * 0.1, hy - hh + 1)]), P.ink("thatch", 3))
    pass  # (the yard wall bar read as a floating black rule)
    g.smoke(s, P, 330, 760, h=44, seed=2, name="smoke-a")
    if night:
        with g.mark(s, "farm-lamps", "lights"):
            g.lamp(s, P, 470, 790, glow=False)

    # ---- the near rim of Sangumburi, brought up: a silver-grass slope, a post fence, a camellia, a black pine,
    # a dol hareubang by the path; the darkest and most contrasted band
    rim = [(x, 846 + 40 * math.sin((x + 200) / 520.0) - 0.03 * x) for x in range(-10, 1621, 20)]
    s.p(g.smooth_path(rim + [(1620, 1040), (-10, 1040)]), P.ink("meadow", 2))
    s.p(g.smooth_path([(x, y + 46 + 10 * math.sin(x / 90.0)) for x, y in rim] + [(1620, 1040), (-10, 1040)]), P.ink("meadow", 3))
    # a path of basalt flags curving down the rim
    s.p(g.smooth_path([(860, 1040), (900, 960), (980, 900), (1040, 862), (1068, 862), (1010, 904), (950, 968), (940, 1040)]),
        P.ink("stone", 1))
    # silver grass (Miscanthus): clumps of arching blades topped by pale plumes, swaying (marked)
    plume = P.ink("meadow", 0) if not night else P.ink("snow", 2)
    with g.mark(s, "silver-grass", "flags"):
        gs = random.Random(31)
        for k in range(16):
            x = gs.uniform(-20, 1620)
            if 840 < x < 1080:
                continue
            y = 880 + gs.uniform(0, 130) + 0.0 * x
            sz = 0.7 + (y - 870) / 140
            for j in range(3):
                bx = x + (j - 1.5) * 6 * sz
                ang = (j - 1.5) * 0.35 + gs.uniform(-0.1, 0.1)
                ln = 46 * sz * gs.uniform(0.85, 1.15)
                tx, ty = bx + math.sin(ang) * ln, y - math.cos(ang) * ln
                s.p(f"M{bx - 2.4 * sz:.1f},{y:.1f} Q{bx:.1f},{y - ln * 0.6:.1f} {tx:.1f},{ty:.1f} Q{bx + 1:.1f},{y - ln * 0.55:.1f} "
                    f"{bx + 2.4 * sz:.1f},{y:.1f} Z", P.ink("meadow", 1))
                s.p(g.smooth_path([(tx - 3 * sz, ty + 2), (tx + math.sin(ang) * 10 * sz, ty - 14 * sz), (tx + 3.5 * sz, ty + 3),
                                   (tx, ty + 8 * sz)]), plume)
    # wooden post-and-rail fence along the rim walk (ref-3)
    for k in range(9):
        fx = 1100 + k * 58
        fy = 884 - k * 4
        s.rect(fx, fy - 40, 6, 42, P.ink("wood", 1))
    s.p(g.path([(1100, 856), (1570, 820), (1570, 826), (1100, 862)]), P.ink("wood", 0))
    s.p(g.path([(1100, 872), (1570, 836), (1570, 841), (1100, 877)]), P.ink("wood", 1))
    # a Japanese black pine framing the left edge (ref-1): a leaning trunk, branches out to flat-topped needle
    # pads with tufted undersides, lit tops toward the light
    pk = P.ink("wood", 2)
    s.p(g.path([(-10, 1040), (40, 1040), (52, 900), (88, 760), (130, 640), (146, 560), (132, 556), (112, 630), (64, 760), (22, 900)]), pk)
    pads = [(150, 548, 240, 60), (250, 650, 200, 52), (30, 690, 160, 48)]
    for (bx, by, bw, bh) in pads:  # branches first, so every pad hangs on the tree
        s.p(g.path([(110 if bx > 110 else 70, by + 70), (bx, by + 4), (bx + 6, by + 10), (118 if bx > 110 else 80, by + 80)]), pk)
    for (bx, by, bw, bh) in pads:
        und = [(bx + bw * 0.5, by + 4)]
        for k in range(4, -1, -1):
            u = k / 4
            und.append((bx - bw * 0.5 + bw * u, by + (9 if k % 2 else 0)))
        crown = [(bx - bw * 0.5, by), (bx - bw * 0.42, by - bh * 0.7), (bx - bw * 0.15, by - bh), (bx + bw * 0.2, by - bh * 0.95),
                 (bx + bw * 0.45, by - bh * 0.6), (bx + bw * 0.5, by)]
        s.p(g.smooth_path(crown + und[1:]), P.ink("conifer", 2))
        s.p(g.smooth_path([(bx - bw * 0.42, by - bh * 0.62), (bx - bw * 0.15, by - bh * 0.94), (bx + bw * 0.12, by - bh * 0.9),
                           (bx - bw * 0.05, by - bh * 0.55)]), P.ink("conifer", 1))
    # a camellia bush (dark glossy leaves, red flowers) under the pine
    cx0, cy0 = 330, 960
    s.p(g.smooth_path([(cx0 - 110, cy0 + 20), (cx0 - 100, cy0 - 60), (cx0 - 40, cy0 - 120), (cx0 + 40, cy0 - 118), (cx0 + 100, cy0 - 56),
                       (cx0 + 112, cy0 + 20)]), P.ink("broadleaf", 3))
    s.p(g.smooth_path([(cx0 - 90, cy0 - 50), (cx0 - 40, cy0 - 110), (cx0 + 20, cy0 - 112), (cx0 - 10, cy0 - 60), (cx0 - 70, cy0 - 20)]),
        P.ink("broadleaf", 2))
    gf = random.Random(4)
    for _ in range(5):  # c4: a few flowers, not an even dot sticker
        a = gf.uniform(0.3, math.pi - 0.3)
        r = gf.uniform(40, 90)
        s.circle(cx0 + math.cos(a) * r, cy0 - 30 - math.sin(a) * r * 0.85, 8, CAMELLIA[mode])
    # dol hareubang: the basalt grandfather -- a tall cap, bulging eyes, hands on the belly, a pitted dark stone
    dx, dy = 1180, 1000
    st, sdk = P.ink("stone", 1), P.ink("stone", 2)
    s.p(g.path([(dx - 34, dy), (dx - 36, dy - 70), (dx - 30, dy - 96), (dx + 30, dy - 96), (dx + 36, dy - 70), (dx + 34, dy)]), st)
    s.p(g.smooth_path([(dx - 32, dy - 92), (dx - 30, dy - 128), (dx, dy - 140), (dx + 30, dy - 128), (dx + 32, dy - 92)]), st)
    s.p(g.smooth_path([(dx - 36, dy - 128), (dx - 30, dy - 168), (dx, dy - 180), (dx + 30, dy - 168), (dx + 36, dy - 128), (dx, dy - 132)]), sdk)
    s.p(g.path([(dx - 44, dy - 128), (dx + 44, dy - 128), (dx + 40, dy - 120), (dx - 40, dy - 120)]), sdk)
    s.p(g.path([(dx + 10, dy - 96), (dx + 36, dy - 70), (dx + 34, dy), (dx + 12, dy)]), sdk)  # shade side
    for ex in (-13, 13):
        s.circle(dx + ex, dy - 112, 6.5, sdk)
    s.p(g.path([(dx - 6, dy - 108), (dx + 6, dy - 108), (dx + 8, dy - 96), (dx - 8, dy - 96)]), sdk)
    s.p(g.path([(dx - 30, dy - 60), (dx - 2, dy - 54), (dx - 2, dy - 46), (dx - 30, dy - 52)]), sdk)
    s.p(g.path([(dx + 2, dy - 40), (dx + 30, dy - 46), (dx + 30, dy - 38), (dx + 2, dy - 32)]), sdk)
    s.p(g.path([(dx - 50, dy + 2), (dx + 50, dy + 2), (dx + 46, dy - 8), (dx - 46, dy - 8)]), P.ink("stone", 3))
    # a walker on the rim path with a Korean-flag pin? no: a hiker in a red coat, poster scale
    g.person(s, P, 1006, 892, 38, coat=P["hiker"], light=lt)
    with g.mark(s, "near-horses", "animals"):  # a Jeju mare and foal grazing on the rim, poster scale
        for (hx, hy, hs, f) in [(640, 1000, 50, 1), (548, 1008, 34, -1)]:
            g.quadruped(s, P, hx, hy, hs, P.ink("wood", 1) if not night else P.ink("wood", 2), "horse", facing=f,
                        lit=P.ink("earth", 1) if not night else P.ink("wall", 2))
    if not night:
        g.birds(s, P, [(700, 300), (728, 288), (752, 304)], s=8)
    else:
        with g.mark(s, "path-lamp", "lights"):
            g.lamp(s, P, 1068, 852, glow=False)
    return s.text()


if __name__ == "__main__":
    if not os.environ.get("GA_OUT"):
        sys.exit("export GA_OUT=/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age first")
    g.render_set(build, PEAK, hours=("noon", "night"), wall_mode="noon", out=os.environ["GA_OUT"], layers=True)
