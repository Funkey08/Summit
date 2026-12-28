"""Ben Nevis from Corpach (Annat shore, Loch Linnhe), Scotland, as a golden-age travel poster (night 2026-12-28, slot 3).

Run: export GA_OUT=<night>/renders/golden-age; nice uv run --with numpy --with pillow --with skia-python python ben_nevis.py
References: references/ben-nevis/ref-1 (May, from the Corpach wreck: the Ben's broad whaleback with Carn Dearg's step on
its left shoulder, the dark dome of Meall an t-Suidhe in front hiding its lower half, the Mamores at the left with
snow streaks, the white harled strip of Caol / Fort William on the far shore, the loch mirror-calm), ref-3/ref-5
(winter/March white plateau), notes.md (sizes: far-shore houses ~6 px, spire ~20 px; birch, gorse, thrift, the
Golden Harvest wreck, Cow Hill plantation blocks with straight edges); _culture/notes.md (Highland cattle, the Jacobite
steam train: black loco + maroon coaches on the West Highland Line, canal sea-lock yachts, heather purple, bracken
rust, white harl, slate). Season: early May (snow on the plateau and in the gullies, gorse in flower).
Skyline: ref-1 px mapped by the summit point (420,315) -> (960,280), scale 3.0, plateau flattened (whaleback 3:1).
Moving elements are marked with galib.mark(): clouds, train, smoke, boats, birds, glints, lights, stars, animals.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import galib as g  # noqa: E402
from galib import path, smooth_path  # noqa: E402

PEAK = "ben-nevis"
SHORE = 655          # far shore / loch surface (design y)
NEAR = 868           # near shore line

OVER = {
    "noon": dict(rock=g.ramp_from("#857a78", spread=0.5), hill=g.ramp_from("#6e6844", spread=0.5),
                 far=["#b6c0d6", "#98a6c4", "#8090b4"], meadow=["#a8b05e", "#8a9a4c", "#6e7e40", "#525e38"],
                 water=["#a8c8d8", "#6e9cb8", "#3e6e94", "#28506e"]),
    "night": dict(light="right"),
    "dusk": dict(light="right"),
}


def lerp_pts(pts, x):
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        if xa <= x <= xb:
            t = (x - xa) / (xb - xa)
            return ya + (yb - ya) * (0.5 - 0.5 * math.cos(math.pi * t))
    return pts[0][1] if x < pts[0][0] else pts[-1][1]


BEN = [(640, 470), (700, 430), (752, 384), (792, 356), (836, 348), (874, 314), (920, 290), (960, 280), (1030, 285),
       (1110, 296), (1190, 318), (1270, 350), (1380, 394), (1500, 452), (1620, 522), (1700, 560)]
MAMORES = [(-40, 428), (0, 420), (80, 426), (150, 438), (230, 424), (300, 416), (380, 410), (450, 412), (520, 424),
           (570, 430), (640, 446), (700, 460), (760, 480)]
_OLD_MAMORES = [(-40, 352), (0, 346), (80, 352), (150, 364), (230, 350), (300, 343), (380, 336), (450, 337), (520, 350),
           (570, 355), (640, 384), (700, 408), (760, 440)]
DOME = [(-40, 610), (120, 585), (300, 540), (460, 498), (600, 462), (720, 440), (820, 428), (900, 425), (980, 432),
        (1080, 452), (1180, 482), (1280, 520), (1380, 566), (1460, 610)]
RIGHT = [(1240, 600), (1330, 566), (1420, 545), (1500, 532), (1580, 528), (1680, 524)]


def ben(x):
    return lerp_pts(BEN, x)


def build(mode, W, H):
    P = g.palette(mode, **OVER.get(mode, {}))
    if mode != "noon":
        # Edinburgh-style: the noon overrides pressed into this hour's light
        base = OVER["noon"]
        if mode == "night":
            # designed moonlit values: far + Ben rock lightest after snow, the dome a step down, the verge darkest
            P["rock"] = ["#7278b0", "#585e98", "#40467e", "#2e3264"]
            P["hill"] = ["#4c5290", "#3a4078", "#2a3062", "#1e224c"]
            P["meadow"] = ["#2c3260", "#232850", "#1a1e42", "#141836"]
            P["far"] = ["#646ca8", "#565e9a", "#484e8a"]
            P["sand"] = ["#4a4a78", "#3e3e6a", "#34345c"]
        else:
            for k in ("rock", "hill", "meadow"):
                P[k] = [g.mix(c, "#c0607a", 0.22) for c in base[k]]
    lt = -1 if P["light"] == "left" else 1
    s = g.Svg(W, H)
    g.sky(s, P, horizon=SHORE)
    if P.night:
        g.night_sky(s, P, seed=31, n=200, ymax=520, moon_xy=(1360, 150),
                    avoid=lambda x, y: y > ben(x) - 10 or math.hypot(x - 1360, y - 150) < 70)
    elif mode == "dusk":
        g.sun_disc(s, P, 1500, 360, 30)
    # clouds: a broad cumulus right, a cloud band clinging to the Ben's right flank (its usual state)
    if not P.night:
        # c5 (audit-c4: the one helmet cloud repeated across the set): Scottish broken cumulus, three uneven lobes
        g.cloud(s, P, 1190, 118, 170, 40, 11, "cloud-high", light=lt)
        g.cloud(s, P, 1410, 168, 250, 54, 23, "cloud-mid", light=lt)
        g.cloud(s, P, 1540, 86, 120, 30, 37, "cloud-far", light=lt, tone=1)
        pass  # (a low cloud behind the Mamores was hidden)
    else:
        g.cloud(s, P, 1100, 160, 240, 44, 5, "cloud-high", light=lt, tone=1)

    nmark = s.mark()
    # ---- far: the Mamores with snow streaks on their tops (light, low contrast)
    mam = [(x, lerp_pts(MAMORES, x)) for x in range(-40, 781, 8)]
    s.p(path(mam + [(780, 700), (-40, 700)]), P.ink("far", 1))
    g.snow_cap(s, lambda x: lerp_pts(MAMORES, x), 0, 600, lambda x: 10 + 8 * math.sin(x / 47.0) ** 2,
               P.ink("snow", 1) if not P.night else P.ink("snow", 2), seed=3, tongue=(4, 12), width=(30, 60), gap=(40, 90))
    for (a, pk, b) in []:   # (shaded wedges on the far tops read as panels)
        s.p(path([(pk, lerp_pts(MAMORES, pk) + 1)] + [(x, lerp_pts(MAMORES, x) + 1) for x in range(pk, b + 1, 8)]
                 + [(b + 30, 560), (pk + 20, 560)]), P.ink("far", 2))

    # ---- the Ben: grey-brown whaleback, white plateau, gully streaks, shaded far flank
    bp = [(x, ben(x)) for x in range(620, 1701, 6)]
    body = path(bp + [(1700, 760), (620, 760)])
    s.p(body, P.ink("rock", 1))
    cid = s.clip(body)
    s.add(f'<g clip-path="url(#{cid})">')
    # heather-brown lower flank (only its top shows over the dome)
    s.p(smooth_path([(600, 440), (800, 410), (1000, 420), (1200, 430), (1400, 470), (1720, 540), (1720, 780), (600, 780)]),
        P.ink("hill", 2))
    # the shaded flank away from the light: the long north-east slope (lit left) / the west face (lit right)
    if lt < 0:
        sh = [(985, 282), (1040, 330), (1080, 400), (1120, 470), (1720, 640), (1720, 240)]
    else:
        sh = [(940, 282), (880, 340), (840, 420), (800, 480), (600, 520), (600, 240)]
    s.p(path(sh), P.ink("rock", 2))
    if False:  # (a shaded riser under Carn Dearg read as a pasted panel)
        s.p(path([(836, ben(836) + 1), (876, ben(876) + 1), (902, 360), (896, 450), (842, 450), (850, 390)]), P.ink("rock", 2))
    # snow: the plateau mantle with blunt tongues, then gullies (narrow at the top, blunt foot)
    cap = g.snow_cap(s, ben, 800, 1330, lambda x: 12 + 26 * math.exp(-((x - 990) / 170.0) ** 2), P.ink("snow", 0), 11,
                     tongue=(5, 14), width=(40, 90), gap=(36, 70))
    for (gx, top_d, ln, w) in []:  # (couloir streaks read as hanging posts)
        # couloirs: narrow where they leave the mantle, widening to a blunt foot
        y0 = ben(gx) + top_d - 8
        s.p(path([(gx - 3, y0), (gx + 3, y0), (gx + w * 0.55, y0 + ln), (gx - w * 0.45, y0 + ln + 3)]), P.ink("snow", 1))
    if False:
        y0 = ben(gx) + top_d - 6
        s.p(path([(gx - 2.5, y0), (gx + 2.5, y0), (gx + w * 0.6, y0 + ln), (gx - w * 0.4, y0 + ln + 4)]), P.ink("snow", 1))
    # the snow on the shaded flank in snow shade (redraw the cap clipped to the shade polygon)
    sc = s.clip(path(sh))
    s.add(f'<g clip-path="url(#{sc})">')
    s.p(path(cap), P.ink("snow", 2))
    s.add("</g>")
    s.add("</g>")

    # ---- Meall an t-Suidhe: the dark heather dome in front of the Ben, lit and shaded sides, a gully
    dp = [(x, lerp_pts(DOME, x)) for x in range(-40, 1461, 8)]
    dbody = path(dp + [(1460, 760), (-40, 760)])
    s.p(dbody, P.ink("hill", 1))
    dc = s.clip(dbody)
    s.add(f'<g clip-path="url(#{dc})">')
    if lt < 0:
        s.p(smooth_path([(910, 420), (1000, 470), (1060, 560), (1100, 700), (1500, 700), (1500, 400)]), P.ink("hill", 2))
    else:
        s.p(smooth_path([(890, 420), (780, 470), (700, 560), (640, 700), (-50, 700), (-50, 400)]), P.ink("hill", 2))
    # bracken-rust lower slopes and a broad gully
    s.p(smooth_path([(-40, 620), (300, 600), (700, 600), (1100, 610), (1460, 640), (1460, 760), (-40, 760)]),
        P.ink("hill", 2))
    # (a dark gully on the dome read as a black spike)
    s.add("</g>")

    # ---- right: Cow Hill with plantation blocks (flat tops, straight edges)
    rp = [(x, lerp_pts(RIGHT, x)) for x in range(1240, 1681, 8)]
    s.p(path(rp + [(1680, 700), (1240, 700)]), P.ink("conifer", 2))
    for (a, b, d) in []:  # (plantation blocks mirrored as floating slabs; Cow Hill is drawn wooded instead)
        top = [(x, lerp_pts(RIGHT, x) + 8) for x in range(a, b + 1, 6)]
        s.p(path(top + [(b + 10, lerp_pts(RIGHT, b) + 8 + d), (a - 10, lerp_pts(RIGHT, a) + 8 + d)]), P.ink("conifer", 2))
        s.p(path(top[: len(top) // 2] + [(top[len(top) // 2][0], top[len(top) // 2][1] + d * 0.6),
                                         (a - 4, top[0][1] + d * 0.6)]), P.ink("conifer", 1))

    # ---- the far shore: birch/alder band, the white harled town strip (Caol left, Fort William right), a spire,
    # the West Highland Line along the water
    shore_trees = []
    rg = random.Random(7)
    x = -20
    while x < 1640:
        r = rg.uniform(9, 16)
        shore_trees.append((x, r))
        x += r * rg.uniform(1.1, 1.6)
    for (tx, r) in shore_trees:
        s.p(g.blob(tx, SHORE - 16, r * 1.2, r * 0.9, rg, n=7, jitter=0.12), P.ink("broadleaf", 2))
    s.rect(-20, SHORE - 14, 1680, 16, P.ink("broadleaf", 3))
    lights = []
    lights += g.far_town(s, P, 40, 520, SHORE - 3, 15, 21, ramp="wall", roofk="slate", name="caol-lights")
    lights += g.far_town(s, P, 980, 1620, SHORE - 3, 17, 22, ramp="wall", roofk="slate", name="fortwilliam-lights")
    # the church spire on the Fort William front
    sx_ = 1190
    s.rect(sx_, SHORE - 30, 9, 28, P.ink("stone", 1))
    s.p(path([(sx_ - 1, SHORE - 30), (sx_ + 4.5, SHORE - 58), (sx_ + 10, SHORE - 30)]), P.ink("slate", 1))
    s.rect(-20, SHORE - 3, 1680, 5, P.ink("stone", 2))       # the shore embankment
    # ---- the loch: mirror of the mountain, broken waterline, glints / moon path, yachts
    g.lake(s, P, SHORE + 2, NEAR + 20, mirror_from=nmark, tint_alpha=0.5)
    # the Jacobite: black loco + maroon coaches on the line along the far shore (drawn after the mirror: the
    # mirror must not carry marks), smoke trailing back
    with g.mark(s, "jacobite", "trains"):
        tx0, ty0 = 300, SHORE - 2
        loco = P.deep("rock")
        s.rect(tx0 + 150, ty0 - 13, 34, 13, loco)
        s.rect(tx0 + 150, ty0 - 19, 12, 7, loco)          # cab
        s.rect(tx0 + 176, ty0 - 20, 5, 8, loco)           # chimney
        s.rect(tx0 + 150, ty0 - 13, 34, 2.4, P.ink("rock", 2))
        maroon = "#7a1e2a" if not P.night else g.mix("#7a1e2a", "#1a1e52", 0.62)
        for k in range(4):
            cx = tx0 + 112 - k * 38
            s.rect(cx, ty0 - 12, 35, 12, maroon)
            s.rect(cx, ty0 - 12, 35, 2.4, loco)
            for j in range(3):
                wx = cx + 4 + j * 11
                if P.night:
                    s.rect(wx, ty0 - 8.5, 7, 4, P["win"])
                    lights.append((wx + 3, ty0 - 6))
    g.smoke(s, P, tx0 + 178, SHORE - 22, h=46, seed=4, name="jacobite-smoke")
    g.waterline(s, P, SHORE + 3, seed=5, ink=P.ink("water", 3))
    if P.night:
        g.streaks(s, P, [(x, y, 0.6) for x, y in lights[::2]], SHORE + 3, NEAR)
        g.glints(s, P, 1360, SHORE + 20, NEAR - 6, 30, 120, seed=9, name="moon-glints", n=40)
    else:
        g.glints(s, P, 600, SHORE + 30, NEAR - 10, 80, 260, seed=9, name="loch-glints", n=26)
    g.boat(s, P, 760, 742, 46, sail=P.ink("wall", 0), name="yacht-1")
    g.boat(s, P, 1080, 700, 30, sail=P.ink("wall", 0), name="yacht-2")

    # ---- the near shore: shingle with the Golden Harvest wreck at the left, a grass verge rising to the right with
    # Highland cattle, sheep, gorse, thrift, a whitewashed cottage, a Scots pine and a birch at the right edge
    shore = [(-20, NEAR + 8), (200, NEAR - 2), (420, NEAR + 4), (640, NEAR), (900, NEAR - 6), (1200, NEAR - 20),
             (1450, NEAR - 34), (1640, NEAR - 40)]
    s.p(smooth_path(shore + [(1640, 1040), (-20, 1040)]), P.ink("sand", 2))          # shingle
    verge = [(560, 1040), (620, 940), (760, 912), (1000, 896), (1250, 874), (1450, 858), (1640, 850), (1640, 1040)]
    s.p(smooth_path(verge), P.ink("meadow", 1))
    s.p(smooth_path([(640, 1040), (720, 960), (1000, 940), (1300, 930), (1640, 926), (1640, 1040)]), P.ink("meadow", 2))
    # weed line along the tide mark
    s.p(path([(x, lerp_pts(shore, x) + 8) for x in range(-20, 600, 20)] + [(x, lerp_pts(shore, x) + 14)
                                                                          for x in range(580, -40, -20)]),
        P.ink("earth", 3))
    # the wreck: rusting hull aground, listing, wheelhouse, mast
    wx, wy = 170, NEAR + 46
    rust = P.ink("roof", 2)
    s.p(path([(wx - 120, wy - 40), (wx + 110, wy - 52), (wx + 140, wy - 66), (wx + 120, wy - 18), (wx - 96, wy)]), rust)
    s.p(path([(wx - 120, wy - 40), (wx + 110, wy - 52), (wx + 108, wy - 42), (wx - 112, wy - 32)]), P.ink("roof", 1)
        if not P.night else P.ink("roof", 1))
    s.p(path([(wx - 60, wy - 44), (wx - 10, wy - 48), (wx - 12, wy - 84), (wx - 56, wy - 80)]), P.ink("wall", 1))
    s.p(path([(wx - 56, wy - 80), (wx - 12, wy - 84), (wx - 8, wy - 92), (wx - 60, wy - 88)]), rust)
    s.rect(wx - 48, wy - 74, 8, 8, P["win"])
    s.rect(wx - 32, wy - 75, 8, 8, P["win"])
    s.rect(wx + 30, wy - 140, 4, 92, P.deep("wood"))
    s.p(path([(wx - 96, wy), (wx + 120, wy - 18), (wx + 120, wy - 10), (wx - 90, wy + 8)]), P.ink("sand", 2)
        if P.night else g.mix(P.ink("sand", 2), P.ink("water", 3), 0.4))  # the wreck's foot sunk into the shingle
    # a whitewashed cottage on the verge (harl, slate, chimney stacks at both gables)
    for (bx_, by_, r_) in [(420, 930, 16), (520, 902, 11), (330, 985, 22), (600, 960, 13), (90, 990, 18)]:
        g.boulder(s, bx_, by_, r_, P.ink("stone", 1), P.ink("stone", 3), seed=bx_, light=lt)
    hl = g.building(s, P, "british_stone", 1170, 892, 84, 46, seed=3, wall="wall", roofk="slate", pitch=0.36)
    for cx in (1166, 1246):
        s.rect(cx, 846 - 26, 10, 18, P.ink("wall", 1))
    if P.night:
        lights += hl
    # Scots pine (orange-red upper trunk, flat-topped dark crowns in shelves) and a birch at the right edge
    px, py = 1330, 880
    s.p(path([(px - 6, py), (px + 6, py), (px + 4, py - 200), (px - 3, py - 200)]), P.ink("roof", 1))
    for (dx, dy, w, h) in [(-36, -196, 96, 44), (30, -226, 120, 52), (-20, -258, 130, 56), (14, -292, 84, 40)]:
        s.add(f'<path d="M{px},{py - 150} L{px + dx * 0.8:.1f},{py + dy + 8:.1f}" stroke="{P.ink("conifer", 2)}" '
              f'stroke-width="5" fill="none"/>')
        s.p(smooth_path([(px + dx - w / 2, py + dy + h * 0.5), (px + dx - w * 0.4, py + dy - h * 0.2), (px + dx, py + dy - h * 0.5),
                         (px + dx + w * 0.42, py + dy - h * 0.3), (px + dx + w / 2, py + dy + h * 0.5)]), P.ink("conifer", 2))
        s.p(smooth_path([(px + dx - w / 2 * (1 if lt < 0 else -1), py + dy + h * 0.1), (px + dx - w * 0.3 * (1 if lt < 0 else -1), py + dy - h * 0.3),
                         (px + dx, py + dy - h * 0.45), (px + dx, py + dy)]), P.ink("conifer", 1))
    bx, by = 1540, 900
    s.p(path([(bx - 7, by), (bx + 7, by), (bx + 3, by - 330), (bx - 2, by - 330)]), P.ink("wall", 0))
    for k in range(4):
        s.rect(bx - 6, by - 60 - k * 66, 12, 5, P.deep("rock"))
    br = random.Random(12)
    for (dx, dy, r) in [(-50, -300, 60), (20, -340, 66), (70, -280, 56), (-20, -240, 54), (40, -220, 48), (-80, -230, 40)]:
        d = g.blob(bx + dx, by + dy, r * 1.05, r * 0.85, br, n=9, jitter=0.16)
        s.p(d, P.ink("broadleaf", 2))
        cc = s.clip(d)
        s.add(f'<g clip-path="url(#{cc})">')
        s.p(g.blob(bx + dx + lt * r * 0.3, by + dy - r * 0.3, r * 0.9, r * 0.7, br, n=8, jitter=0.16), P.ink("broadleaf", 0))
        s.add("</g>")
    # gorse mounds (spiky dense, gold flowers) and thrift cushions on the verge
    gr = random.Random(5)
    for (gx, gy, w, hh) in [(700, 930, 120, 40), (920, 912, 90, 32)]:
        top = [(gx + w * t / 8, gy - hh * (0.3 + 0.7 * math.sin(math.pi * t / 8) ** 0.6) * gr.uniform(0.8, 1.1)) for t in range(9)]
        s.p(path(top + [(gx + w, gy + 6), (gx, gy + 6)]), P.ink("conifer", 1))
        for (tx, ty) in top[1:-1]:
            if gr.random() < 0.8:
                s.p(g.blob(tx, ty + 6, 9, 6, gr, n=7, jitter=0.2), P["flag_yellow"] if not P.night else P.ink("thatch", 1))
    for (tx, ty) in []:  # c4: thrift cushions dropped (one ink too many, minor element)
        s.p(g.blob(tx, ty, 16, 8, gr, n=7, jitter=0.15), "#d88aa8" if not P.night else P.ink("roof", 0))
    # Highland cattle (shaggy red-brown, long horns) and sheep on the verge (marked: they graze)
    with g.mark(s, "cattle", "animals"):
        coat = P.ink("roof", 1) if not P.night else g.mix("#a0522d", "#1a1e52", 0.65)  # c4: shares the roof ink (inks <= 26)
        for k, (cx, cy, sc, f) in enumerate([(1000, 936, 32, -1), (1100, 922, 27, 1)]):   # c5: ~half the cottage width
            g.quadruped(s, P, cx, cy, sc, coat, kind="cow", facing=f, lit=None)
            # c5: horns scaled with the beast and seated on the poll (the first one grazes, head low)
            hx_, hy_ = (cx + f * 1.12 * sc, cy - 0.36 * sc) if k == 0 else (cx + f * 0.95 * sc, cy - 0.84 * sc)
            s.add(f'<path d="M{hx_ - 0.32 * sc:.1f},{hy_:.1f} Q{hx_:.1f},{hy_ - 0.13 * sc:.1f} {hx_ + 0.32 * sc:.1f},{hy_:.1f}" '
                  f'stroke="{P.ink("wall", 0)}" stroke-width="2.6" fill="none" stroke-linecap="round"/>')
        for (cx, cy, sc, f) in [(850, 948, 24, 1), (1250, 916, 20, -1)]:
            g.quadruped(s, P, cx, cy, sc, P.ink("wall", 0), kind="sheep", facing=f)
    # oystercatchers / gulls over the loch
    if not P.night:
        g.birds(s, P, [(640, 560), (676, 584), (1180, 600)], s=9, name="gulls")
    return s.text()


if __name__ == "__main__":
    if "GA_OUT" not in os.environ:
        sys.exit("export GA_OUT=<night>/renders/golden-age first")
    g.render_set(build, PEAK, hours=("noon", "night", "dusk"), wall_mode="dusk", layers=True)
