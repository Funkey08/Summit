"""The Matterhorn from the Riffelsee, golden-age poster, with plants, rocks, buildings and ground drawn fresh
(g-details-c, kit_fresh.py). Sky, far ranges, the pyramid, water and camera come from matterhorn.py unchanged;
everything nearer than the pyramid's foot is new.

Run: export GA_OUT=...; nice uv run --with numpy --with pillow --with skia-python python matterhorn_fresh.py
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import galib  # noqa: E402
import kit_fresh as kf  # noqa: E402
from s3marks import mopen, mclose  # noqa: E402
from poster import (Svg, load_peak, ridge_pts, path, smooth_path, mirror, stars, moon_path)  # noqa: E402

PEAK = load_peak("matterhorn")
DY = 40.0
FRAME = (1.25, 700)      # visible design area: x 0..1280, y 140..960


def ymap(y):
    return y + DY


PAL = {
    "noon": dict(
        sky=[(0, "#1d3a8c"), (0.5, "#4f82c8"), (0.85, "#a9c9e4"), (1, "#dbe8ee")],
        far="#9db2d6", far_snow="#e9f0f9", far_shade="#c4d3ea",
        east="#a8978a", east_dark="#867469", east_snow="#fbf8f2", north="#3e4f8c", north_snow="#a8bce0",
        block="#6c5a52", glacier="#eef3fa", glacier_shade="#bccbe6", foot="#56628c",
        lake=[(0, "#2e6a78"), (1, "#173f4c")], lake_tint="#174150", lake_a=0.42, streak="#c6e0ea",
        train="#c8302a", twin="#f6efe0", light="left"),
    "night": dict(
        sky=[(0, "#070a26"), (0.55, "#1a1d55"), (0.9, "#323475"), (1, "#3f3f80")],
        far="#2a2e66", far_snow="#7d86c2", far_shade="#565e9e",
        east="#0e1032", east_dark="#0a0b28", east_snow="#4e5694", north="#6a72b0", north_snow="#dde4fa",
        block="#0c0d2c", glacier="#9aa6d8", glacier_shade="#4a5290", foot="#1e2152",
        lake=[(0, "#1c2258"), (1, "#10143a")], lake_tint="#10143a", lake_a=0.45, streak="#f1e2ad",
        train="#3a1830", twin="#ffcf6a", light="right"),
}

# ---- the new near/middle inks (noon: warm lights, cool shadows; night: moonlit edges on near-black blues)
INK = {
    "noon": dict(
        crag="#4a504a", crag_lit="#60645a", crag_ledge="#82826e", crag_deep="#2a302e", crag_rust="#7a5a40",
        crag_sh="#3a4046", scree="#8e8c80", scree_sh="#6a6c6a",
        forest=dict(lit="#7f9a4c", mid="#4f6e3e", shade="#2f4a34", deep="#1b2e26", trunk="#4a3426", far="#43604a"),
        larch=dict(lit="#c2bc5c", mid="#97983e", shade="#66702e", deep="#2c3a26", trunk="#5a3a26"),
        house=dict(wall_lit="#f4eee2", wall_sh="#b9b6b8", wood_lit="#8c5634", wood_sh="#52301f", roof_lit="#a4a2a6",
                   roof_sh="#666870", roof_edge="#3e3c44", deep="#2a1e1e", frame="#efe6d4", pane="#30262a",
                   win_lit="#ffcf6a", stone="#8a8a88", ground_sh="#3e4a24", clock="#c8a040"),
        rock=dict(lit="#d0ccbc", mid="#a09e96", shade="#6c7076", deep="#3a3c42", lichen="#cbb960",
                  tuft_lit="#93a24a", tuft_sh="#56632c", ground_sh="#3e4a24", stem="#c9b98a",
                  tuft_head="#fbf8f0", tuft_head_sh="#d6d8de"),
        turf="#76803c", turf2="#627034", turf3="#4c5a2c", turf_far="#86884e", tex_lit="#8d9850", tex_dk="#56622e",
        tex_far="#93945a", shelf="#7f8a42", shelf2="#66743a", hay="#a4a256", swell="#6c7a38", tus_top="#70803a",
        path=dict(path="#c6b48a", path_sh="#9a8862", stone="#9a9a94", stone_lit="#cfcbbd", stone_sh="#6c7076"),
        wall=dict(stone="#8e8e88", stone_lit="#bdb9ac", stone_sh="#55585a"),
        flowers=["#2f4cb4", "#ece4d0", "#c25082", "#dcb436"], smoke="#e6e2da", smoke_sh="#c4c4cc",
        bird="#2a2c40", flag_r="#d22a2a", flag_w="#ffffff", pole="#4a3a34",
        hiker=dict(coat="#b8322a", coat_sh="#7e2422", dark="#2a2226", pack="#3e5a7a", pack_lit="#6a86a2", skin="#e0b090"),
        cow=dict(body="#3a2a26", body_lit="#6e5242", dark="#22181a", horn="#e8dcc0", ground_sh="#56622e"),
    ),
    "night": dict(
        crag="#14173a", crag_lit="#262a5c", crag_ledge="#3c4282", crag_deep="#0a0b22", crag_rust="#1e1c40",
        crag_sh="#10122e", scree="#2a2e60", scree_sh="#1a1d44",
        forest=dict(lit="#323a78", mid="#1a1f4c", shade="#11143a", deep="#0a0c24", trunk="#0c0d26", far="#181c48"),
        larch=dict(lit="#3e4478", mid="#22264e", shade="#151838", deep="#0a0c24", trunk="#0c0d26"),
        house=dict(wall_lit="#6a70ac", wall_sh="#2c2e62", wood_lit="#2e2852", wood_sh="#1a1838", roof_lit="#7076b0",
                   roof_sh="#2a2c58", roof_edge="#141430", deep="#0b0b20", frame="#3c3e74", pane="#141432",
                   win_lit="#ffcf6a", stone="#33366a", ground_sh="#0a0b22", clock="#8a7a5a"),
        rock=dict(lit="#6a70a8", mid="#30346a", shade="#1c1f48", deep="#0a0b22", lichen="#4a4c7c",
                  tuft_lit="#3e468a", tuft_sh="#10132e", ground_sh="#0a0b22", stem="#4a4a80",
                  tuft_head="#b8bce8", tuft_head_sh="#6a6ea8"),
        turf="#1a1d46", turf2="#14173a", turf3="#0e1030", turf_far="#1c1f48", tex_lit="#2c3270", tex_dk="#0b0d26",
        tex_far="#20244e", shelf="#1a1d46", shelf2="#131638", hay="#22265a", swell="#20245a", tus_top="#20245a",
        path=dict(path="#3a3e74", path_sh="#22254e", stone="#2a2d5e", stone_lit="#5a60a0", stone_sh="#14163a"),
        wall=dict(stone="#262a5a", stone_lit="#4a5090", stone_sh="#10122e"),
        flowers=["#3a3e80", "#7a80c0"], smoke="#4a4e88", smoke_sh="#33366a",
        bird="#0a0b20", flag_r="#5a2440", flag_w="#8a8cc0", pole="#0e0f2a",
        hiker=dict(coat="#3a2040", coat_sh="#241634", dark="#0b0b20", pack="#1e2450", pack_lit="#3a4280", skin="#5a4a70"),
        cow=dict(body="#12112c", body_lit="#2e3266", dark="#0a0a1e", horn="#5a5e96", ground_sh="#0c0e28"),
    ),
}


def hill_top(x):
    """The left hill's (Riffelhorn side) skyline: a craggy summit near the frame edge, a stepped ridge down to the
    shore. Kept under y 440 inside the title box (x < 512)."""
    pts = [(-10, 540), (30, 522), (62, 506), (88, 492), (112, 500), (138, 486), (168, 503), (205, 520), (238, 548),
           (282, 566), (330, 600), (372, 616), (420, 650), (470, 676), (520, 706), (575, 735), (640, 760), (700, 770)]
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        if xa <= x <= xb:
            return ya + (yb - ya) * (x - xa) / (xb - xa)
    return pts[-1][1] if x > 0 else pts[0][1]


def build(mode, W, H):
    c = PAL[mode]
    I = INK[mode]
    night = mode == "night"
    lt = -1 if c["light"] == "left" else 1
    s = Svg(W, H)
    WATER = ymap(PEAK["water"]["y"])  # ~765
    rng = random.Random(7)

    # ================================================================ sky (as matterhorn.py)
    s.rect(0, 0, W, WATER + 2, s.vgrad(c["sky"], 0, WATER))
    if night:
        moon = (1150, 262)
        with galib.mark(s, "stars", "stars"):
            stars(s, random.Random(12), 260, 600, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70)
        galib.glow(s, *moon, 112, "#c9c3ef", 0.3, steps=3)
        galib.moon(s, {"moon": "#fbf3d6"}, *moon, r=40, phase=0.5, tilt=180)
    else:
        pass   # clear noon sky (the summit banner/sky clouds read as stickers on this scene)

    mark = s.mark()
    # ================================================================ far ranges + the pyramid (as matterhorn.py)
    far = ridge_pts(PEAK["layers"][1]["ridge"], ymap, tol=3.0)
    fd = path(far + [(1600, WATER + 6), (0, WATER + 6)])
    s.p(fd, c["far"])
    fc = s.clip(fd)
    s.add(f'<g clip-path="url(#{fc})">')
    s.p(path([(x, y - 2) for x, y in far] + [(x, y + 18 + 10 * math.sin(x / 23.0)) for x, y in far[::-1]]), c["far_snow"])
    s.add("</g>")
    pts = ridge_pts(PEAK["layers"][2]["ridge"], ymap, tol=2.5)
    sx, sy = min(pts, key=lambda p: p[1])
    m = path(pts + [(1600, WATER + 6), (0, WATER + 6)])
    mc = s.clip(m)
    s.add(f'<g clip-path="url(#{mc})">')
    s.p(m, c["glacier"])
    s.p(path([(0, 600), (300, 575), (520, 560), (640, 600), (700, 640), (0, 700)]), c["glacier_shade"])
    s.p(path([(0, 650), (400, 640), (700, 665), (1600, 700), (1600, WATER + 6), (0, WATER + 6)]), c["foot"])
    hornli = [(sx + 4, sy + 6), (sx + 40, sy + 70), (sx + 95, sy + 165), (sx + 160, sy + 262), (sx + 250, sy + 360), (sx + 330, sy + 420)]
    foot = [(sx + 330, sy + 420)] + [(x, 640 + 10 * math.sin(x / 31.0) + 6 * math.sin(x / 11.0)) for x in range(int(sx + 230), 300, -24)] + [(300, 640)]
    east = path([(sx - 2, sy - 2)] + hornli[1:] + foot[1:] + [(170, 610), (40, 560), (40, sy)])
    north = path(hornli + [(sx + 560, 780), (1600, 780), (1600, sy - 10), (sx + 4, sy - 12), (sx - 6, sy - 12)])
    s.p(east, c["east"])
    s.p(north, c["north"])
    s.p(path([(300, sy + 330), (sx + 160, sy + 262)] + hornli[4:] + foot[1:]), c["east_dark"])
    s.p(path([(sx - 2, sy - 2), (sx - 40, sy + 62), (sx + 10, sy + 52), (sx + 40, sy + 70), (sx + 4, sy + 6)]), c["block"])
    r2 = random.Random(31)
    ec = s.clip(east)
    s.add(f'<g clip-path="url(#{ec})">')
    # snow held on the face's strata: few, short, broken ledges of different lengths, all at the strata's one tilt,
    # each a run of 2-4 pieces with gaps (a ledge breaks where the rock steps), in two snow tones (full snow on the
    # upper face, a greyed snow lower down and on the short pieces); no shadow lip (it read as stickers)
    snow2 = "#d8d0c6" if not night else "#363c78"
    strata = "#9a8a7e" if not night else "#0c0d2c"
    tilt = -0.17
    # the strata themselves first: long faint broken bands at the one tilt (the ledges then sit on them)
    yb_ = sy + 60
    while yb_ < sy + 400:
        xb_ = sx - 340 + r2.uniform(0, 80)
        while xb_ < sx + 300:
            L = r2.uniform(90, 260)
            t = r2.uniform(2.5, 5.0)
            y0 = yb_ + (xb_ - (sx - 340)) * tilt
            s.p(path([(xb_, y0 + t * 0.5), (xb_ + L * 0.1, y0 + L * 0.1 * tilt), (xb_ + L, y0 + L * tilt + t * 0.3),
                      (xb_ + L * 0.9, y0 + L * 0.9 * tilt + t), (xb_ + L * 0.2, y0 + L * 0.2 * tilt + t * 1.1)]), strata)
            if r2.random() < 0.55:   # snow lying on this ledge: 1-3 broken pieces sitting on the band's top edge
                for k in range(r2.randint(1, 3)):
                    a_ = r2.uniform(0.05, 0.7)
                    w = L * r2.uniform(0.12, 0.3)
                    ts = r2.uniform(3.0, 5.0)
                    px0 = xb_ + L * a_
                    py0 = y0 + L * a_ * tilt
                    col = c["east_snow"] if (yb_ < sy + 230 and k == 0) or r2.random() < 0.3 else snow2
                    s.p(path([(px0, py0 + 0.8), (px0 + w * 0.15, py0 - ts * 0.6), (px0 + w * 0.8, py0 + w * 0.8 * tilt - ts * 0.75),
                              (px0 + w, py0 + w * tilt + 0.6), (px0 + w * 0.5, py0 + w * 0.5 * tilt + 1.4)]), col)
            xb_ += L + r2.uniform(30, 90)
        yb_ += r2.uniform(24, 38)
    y = sy + 999   # (cycle 2: the free-standing ledge rows are replaced by snow sitting on the strata above)
    row = 0
    while y < sy + 360:
        xa = sx - 300 + r2.uniform(0, 120) + (row % 2) * 70
        while xa < sx + 260:
            L = r2.choice((50, 80, 110, 150)) * r2.uniform(0.8, 1.15)
            if r2.random() < 0.42:
                pieces = r2.randint(2, 3)
                x = xa
                for k in range(pieces):
                    w = L * r2.uniform(0.3, 0.6)
                    t = r2.uniform(3.0, 5.5) * (1.0 if k else 1.2)
                    col = c["east_snow"] if (y < sy + 230 and k == 0) or r2.random() < 0.35 else snow2
                    yy = y + (x - xa) * tilt
                    s.p(path([(x, yy + t * 0.4), (x + w * 0.2, yy - 0.6), (x + w, yy + w * tilt),
                              (x + w * 0.85, yy + w * tilt + t * 0.7), (x + w * 0.35, yy + w * 0.35 * tilt + t)]), col)
                    x += w + r2.uniform(4, 9)
                xa = x + r2.uniform(60, 140)
            else:
                xa += L + r2.uniform(40, 90)
        y += r2.uniform(52, 70)
        row += 1
    s.add("</g>")
    nc = s.clip(north)
    s.add(f'<g clip-path="url(#{nc})">')
    y = sy + 30
    while y < sy + 420:
        x = sx
        while x < sx + 560:
            w = r2.uniform(40, 150)
            t = r2.uniform(4, 14)
            if r2.random() < 0.65:
                s.p(path([(x, y), (x + w * 0.4, y + w * 0.02), (x + w, y + w * 0.14), (x + w * 0.6, y + w * 0.12 + t), (x + 6, y + t)]), c["north_snow"])
            x += w + r2.uniform(6, 30)
        y += r2.uniform(30, 48)
    s.add("</g>")
    s.p(path([(0, 688), (500, 694), (900, 700), (1600, 706), (1600, WATER + 6), (0, WATER + 6)]), c["foot"])
    s.add("</g>")

    # ================================================================ NEW: far ground under the pyramid's foot
    # moraine benches with fine low-contrast texture (far grain): two terraces of rock and turf
    fg = lambda x: 712 + 6 * math.sin(x / 70.0) + 0.012 * (x - 600)
    s.p(path([(560, 760)] + [(x, fg(x)) for x in range(560, 1610, 20)] + [(1610, 770), (560, 770)]), I["scree_sh"])
    s.p(path([(560, 760)] + [(x, fg(x) + 4 + 3 * math.sin(x / 23.0)) for x in range(560, 1610, 16)] + [(1610, 770), (560, 770)]), I["turf_far"])
    kf.ground_texture(s, 600, 1610, 724, 760, I["tex_far"], seed=3, near_y=780, far_mark=(7, 2.4), near_mark=(8, 2.6),
                      density=0.4)
    # a far stand of stone pines on the bench (two inks, small spires)
    # lateral moraine crests (long low ridges, lit crest + shade flank) and a few far blocks
    kf.ground_texture(s, 600, 1610, 720, 762, I["tex_dk"], seed=31, near_y=790, far_mark=(7, 2.4), near_mark=(8, 2.6),
                      density=0.35)
    for k in range(9):
        r_ = random.Random(30 + k)
        x_ = 620 + k * 70 + r_.uniform(-20, 20)
        kf.stone(s, x_, fg(x_) + r_.uniform(10, 30), r_.uniform(4.0, 5.0), dict(lit=I["crag_ledge"], mid=I["scree"],
                                                                               shade=I["scree_sh"]), lt, r_)
    # the bench's own texture: darker turf hollows and pale scree patches (moraine), lying along the slope
    pr = random.Random(36)
    for k in range(9):
        cx_ = 630 + k * 72 + pr.uniform(-20, 20)
        cy_ = fg(cx_) + pr.uniform(14, 40)
        w_, h_ = pr.uniform(30, 64), pr.uniform(4, 7)
        col = I["turf2"] if k % 3 else I["scree"]
        s.p(smooth_path([(cx_ - w_, cy_), (cx_ - w_ * 0.4, cy_ - h_), (cx_ + w_ * 0.5, cy_ - h_ * 0.8), (cx_ + w_, cy_ + 1),
                         (cx_ + w_ * 0.3, cy_ + h_ * 0.6), (cx_ - w_ * 0.5, cy_ + h_ * 0.5)]), col)
        if col == I["scree"]:
            for j in range(3):
                kf.stone(s, cx_ + pr.uniform(-w_ * 0.6, w_ * 0.6), cy_ + pr.uniform(-1, 3), pr.uniform(3.2, 4.4),
                         dict(lit=I["crag_ledge"], mid=I["scree_sh"], shade=I["crag_sh"]), lt, pr)
    # the bench's middle-ground life: a zigzag path, rock outcrops seated in turf, clumps of stone pine and larch
    kf.foot_path(s, [(1010, 737), (930, 744), (860, 741), (790, 750), (720, 756), (660, 762)], 3.2, 5.0, I["path"], seed=33,
                 stones=False, lt=lt)
    RB = dict(I["rock"], lit=I["crag_ledge"], mid=I["scree"], shade=I["scree_sh"], deep=I["crag_sh"])
    for k, (bx, by, bw, bh) in enumerate([(780, 740, 24, 9), (1080, 735, 28, 10), (1190, 744, 20, 8), (905, 756, 18, 7)]):
        kf.boulder(s, bx, by, bw, bh, RB, lt, random.Random(140 + k), tufts=False, lichen=False, cracks=1 if bw > 35 else 0)
    FB = I["forest"]
    for k, (cx0, cy0, n, hh) in enumerate([(640, 750, 5, 22), (700, 744, 3, 18), (850, 736, 4, 20), (1130, 728, 4, 19),
                                          (1240, 724, 3, 18)]):
        r_ = random.Random(150 + k)
        for j in range(n):
            x_ = cx0 + j * hh * 0.42 + r_.uniform(-3, 3)
            kk = "larch" if r_.random() < 0.25 else "arolla"
            kf.conifer(s, x_, cy0 + r_.uniform(-2, 2) + (j % 2) * 3, hh * r_.uniform(0.8, 1.15), I["larch"] if kk == "larch" else FB,
                       lt, r_, kind=kk)

    # ================================================================ NEW: the left hill (crag + forest)
    hill = [(x, hill_top(x)) for x in range(-10, 711, 6)]
    hd = path(hill + [(710, WATER + 3), (-10, WATER + 3)])
    s.p(hd, I["crag"])
    hc = s.clip(hd)
    s.add(f'<g clip-path="url(#{hc})">')
    # the crag as fall-line rock slabs of uneven width hung from the skyline (Riffelhorn ref-4/ref-6): each slab
    # leans down-slope, ends at its own depth in a stepped foot (the steps read as ledges), and takes one of three
    # values (sunlit, body, shade) so neighbours never repeat; a few broad cliff bands cross the lower face
    hr = random.Random(41)
    sg = -lt
    x = -10.0
    prev = None
    while x < 640:
        w = hr.uniform(26, 74)
        xa, xb = x, x + w
        D = hr.uniform(70, 200) * (1.0 if xa < 420 else 0.6)
        lean = 0.22 * sg
        tone = hr.choice(["crag_lit", "crag_lit", "crag", "crag_sh"])
        if tone == prev:
            tone = "crag_sh" if tone == "crag_lit" else "crag_lit"
        prev = tone
        if tone != "crag":
            top = [(xx, hill_top(xx) - 2) for xx in (xa, (xa + xb) / 2, xb)]
            st1 = hr.uniform(0.45, 0.8)
            foot_ = [(xb - lean * D * 0.5 * st1 + hr.uniform(-4, 4), hill_top(xb) + D * st1),
                     (xb - w * 0.3 - lean * D * 0.6, hill_top(xb) + D * st1 + 2),
                     ((xa + xb) / 2 - lean * D, hill_top(xa) + D),
                     (xa - lean * D, hill_top(xa) + D * hr.uniform(0.85, 1.05))]
            s.p(path(top + foot_), I[tone])
            if tone == "crag_lit" and hr.random() < 0.6:
                # the slab's sunlit top facet
                s.p(path([top[0], top[1], top[2], (xb - 4, hill_top(xb) + 14), (xa + 2, hill_top(xa) + 22)]), I["crag_ledge"])
        x = xb + hr.uniform(-6, 10)
    # (cliff bands across the slabs read as planks: none)
    s.add("</g>")
    # scree aprons at the foot of the gullies (pale, graded stones)
    for k, (ax, ay) in enumerate([(160, 640), (330, 680), (450, 712)]):
        s.p(path([(ax - 10, ay), (ax + 12, ay), (ax + 48, ay + 58), (ax - 40, ay + 58)]), I["scree_sh"])
        kf.scree(s, ax - 34, ax + 40, ay + 6, ay + 54, dict(lit=I["crag_ledge"], mid=I["scree"], shade=I["crag_deep"]), lt,
                 seed=50 + k, size=(2.6, 6.5), n=14)
    # the forest climbing the hill's lower flank: an upper open stand, a dense shore stand (larches mixed in)
    kf.stand(s, -10, 470, lambda x: min(WATER - 22, hill_top(x) + 150), I["forest"], lt, seed=61, h=(24, 36), rows=3,
             kinds=("arolla", "spruce"), Kl=I["larch"], larch_share=0.2, gullies=2, density=0.85)
    kf.stand(s, -10, 610, lambda x: min(WATER - 2, hill_top(x) + 210), I["forest"], lt, seed=62, h=(30, 46), rows=4,
             kinds=("arolla", "spruce", "spruce"), Kl=I["larch"], larch_share=0.22, gullies=2, density=1.0)

    # ================================================================ right slope + train (slope shape as before)
    near = PEAK["layers"][3]["ridge"]
    npts = ridge_pts(near, ymap, tol=3.0)
    slope = [(1020, WATER + 3), (1090, WATER - 4), (1140, WATER - 11), (1185, WATER - 18)] + \
            [(x, min(y, WATER - 14)) for x, y in npts if x >= 1200] + [(1600, WATER + 3)]
    sd = path(slope)
    s.p(sd, I["turf"])
    sc = s.clip(sd)
    s.add(f'<g clip-path="url(#{sc})">')
    s.p(path([(1000, 772), (1180, 740), (1400, 700), (1600, 660), (1600, 800), (1000, 800)]), I["turf2"])
    kf.ground_texture(s, 1020, 1610, min(y for _, y in slope) - 5, WATER + 3, I["tex_dk"], seed=8, near_y=800,
                      far_mark=(7, 2.4), near_mark=(9, 2.8), density=0.45, slope=-0.25)
    s.add("</g>")
    for k, (bx, by) in enumerate([(1100, WATER - 3), (1240, WATER - 18), (1150, WATER - 9)]):
        kf.boulder(s, bx, by, 16 + 4 * k, 9 + 2 * k, I["rock"], lt, random.Random(70 + k), tufts=False, lichen=False, cracks=0)

    def ry(x):
        i = min(400, max(0, int(round(x / 4))))
        return ymap(near[i])
    # the cog railway's track bed on the slope (static, outside the train's motion mark): pale ballast + dark rail
    tb = [(1070, WATER - 1.3), (1100, WATER - 5.4), (1212, WATER - 20.9), (1300, WATER - 33), (1420, WATER - 50)]
    s.p(path([(x, y + 1.2) for x, y in tb] + [(x, y - 1.4) for x, y in tb[::-1]]), I["path"]["stone"])
    s.p(path([(x, y + 0.2) for x, y in tb] + [(x, y - 1.0) for x, y in tb[::-1]]), I["crag_deep"])
    mopen(s, "gornergrat-train", "trains")
    # the red Gornergrat cog train: two cars, each a body with a lit upper flank and shaded skirt, a pale roof with a
    # dark lip, framed windows (one band, dark mullions), a raked cab front on the leading car, dark bogies, pantograph
    tr_lit = "#e0453a" if not night else "#4a2040"
    tr_sh = "#8e1e1e" if not night else "#24102a"
    tr_roof = "#d8d2c8" if not night else "#2a2c58"
    tr_dk = "#2a2226" if not night else "#0a0a1c"
    def sl(x):   # the right slope's top (the train runs on it, above the shore lip)
        pts_ = [(1090, WATER - 4), (1140, WATER - 11), (1185, WATER - 18), (1240, WATER - 24), (1300, WATER - 30)]
        for (xa, ya), (xb, yb) in zip(pts_, pts_[1:]):
            if xa <= x <= xb:
                return ya + (yb - ya) * (x - xa) / (xb - xa)
        return pts_[-1][1]
    for k in range(2):
        tx = 1100 + k * 56
        ty = sl(1100) + (tx - 1100) * (sl(1212) - sl(1100)) / 112 + 0.5
        ang = math.degrees(math.atan2(sl(1212) - sl(1100), 112))
        lead = k == 0
        g = [f'<g transform="translate({tx:.1f},{ty:.1f}) rotate({ang:.1f}) scale(1.55)">']
        body = "M0,-1.2 L34,-1.2 L34,-7.2 L1.6,-7.2 L0,-5 Z" if lead else "M0,-1.2 L34,-1.2 L34,-7.2 L0,-7.2 Z"
        g.append(f'<path d="{body}" fill="{c["train"]}"/>')
        g.append(f'<rect x="0.8" y="-7.2" width="33.2" height="1.6" fill="{tr_lit}"/>')
        g.append(f'<rect x="0" y="-2.4" width="34" height="1.2" fill="{tr_sh}"/>')
        g.append(f'<path d="M0.6,-7.2 L34,-7.2 L33.6,-8.2 L2,-8.2 Z" fill="{tr_roof}"/>')
        g.append(f'<rect x="0.6" y="-7.4" width="33.4" height="0.5" fill="{tr_dk}"/>')
        g.append(f'<rect x="3" y="-5.6" width="29" height="2.7" fill="{tr_dk}"/>')
        for j in range(5):
            g.append(f'<rect x="{3.5 + j * 5.7:.1f}" y="-5.3" width="4.4" height="2.1" fill="{c["twin"]}"/>')
        g.append(f'<rect x="4" y="-1.2" width="7" height="1.4" fill="{tr_dk}"/><rect x="23" y="-1.2" width="7" height="1.4" fill="{tr_dk}"/>')
        if lead:
            g.append(f'<path d="M14,-8.2 L17,-10.6 L20,-8.2" fill="none" stroke="{tr_dk}" stroke-width="0.7"/>')
        g.append("</g>")
        s.add("".join(g))
    mclose(s)

    SHELF = [[(90, WATER + 4), (110, WATER - 16), (170, WATER - 30), (260, WATER - 38), (360, WATER - 40), (450, WATER - 32),
             (520, WATER - 18), (560, WATER + 4)]]

    # ================================================================ the Riffelsee mirrors everything above
    s.rect(0, WATER, W, H - WATER, s.vgrad(c["lake"], WATER, 920))
    mirror(s, mark, WATER, c["lake_tint"], c["lake_a"])
    gid = s.uid("lg")
    s.defs.append(f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="0" y1="{WATER + 30}" x2="0" '
                  f'y2="{WATER + 150}"><stop offset="0" stop-color="{c["lake_tint"]}" stop-opacity="0"/>'
                  f'<stop offset="1" stop-color="{c["lake_tint"]}" stop-opacity="0.85"/></linearGradient>')
    s.rect(0, WATER + 30, W, H - WATER, f"url(#{gid})")
    if night:
        # sparse thin glints in a cone under the moon (a stacked moon path read as a ladder), left of the framing pine
        galib.moon_glitter(s, {}, 1110, WATER, WATER + 105, 95, n=12, spread=46, name="moon-glints", colour=c["streak"])

    # ================================================================ NEW: the village on the shelf (after the mirror)
    H_ = I["house"]
    hrng = random.Random(81)
    gyf = lambda x: WATER - 40 + 0.0004 * (x - 330) ** 2      # shelf ground (approx.)
    # the Riffelberg hotel on the far bench (stone storeys, slab roof; after the mirror so it does not reflect as a box)
    HS = dict(I["house"], wood_lit=I["house"]["wall_lit"], wood_sh=I["house"]["wall_sh"])
    kf.chalet(s, 1000, 738, 26, HS, lt, random.Random(160), night=night, storeys=2, facing=-1)
    for j, (x_, h_) in enumerate(((1024, 20), (1034, 16), (976, 18))):
        kf.conifer(s, x_, 741 + j, h_, I["forest"], lt, random.Random(170 + j), kind="arolla")
    # the shore shelf (drawn after the mirror: its mirrored lens read as a flat green slab on the water)
    s.p(smooth_path(SHELF[0]), I["shelf"])
    s.p(smooth_path([(360, WATER - 40), (450, WATER - 32), (520, WATER - 18), (560, WATER + 4), (470, WATER + 4), (430, WATER - 18)]),
        I["shelf2"])
    # field strips + a hedge-row of small trees behind the houses (middle ground texture)
    kf.ground_texture(s, 130, 540, WATER - 40, WATER - 2, I["shelf2"], seed=9, near_y=WATER + 10, far_mark=(5, 2.2),
                      near_mark=(7, 2.6), density=0.5, clip_fn=lambda x, y: y > gyf(x) + 3)
    # in front of the houses: hay meadow strips and a kitchen garden fenced along the shore, a lane from the church
    # down to a landing stage (the village's own ground texture, middle-distance grain)
    W_ = WATER
    for k, (xa, xb, ya, yb, col) in enumerate([(140, 230, W_ - 20, W_ - 6, I["hay"]), (236, 330, W_ - 22, W_ - 8, I["shelf2"]),
                                               (420, 500, W_ - 18, W_ - 7, I["hay"]), (505, 545, W_ - 12, W_ - 4, I["shelf2"])]):
        s.p(path([(xa + 6, ya), (xb + 4, ya + 1), (xb - 4, yb), (xa - 4, yb)]), col)
        for j in range(1, 3):   # mown rows: a darker band across each strip
            yy = ya + (yb - ya) * j / 3
            s.p(path([(xa + 4 - 6 * j / 3, yy - 0.9), (xb + 2 - 6 * j / 3, yy - 0.9), (xb + 1 - 6 * j / 3, yy + 0.9), (xa + 3 - 6 * j / 3, yy + 0.9)]),
                I["shelf2"] if col == I["hay"] else I["tex_dk"])
    kf.fence(s, [(140, W_ - 5), (190, W_ - 5.5), (240, W_ - 7), (290, W_ - 8), (330, W_ - 8.5)], 5.5, I["house"], 3)
    kf.foot_path(s, [(372, W_ - 38), (380, W_ - 26), (392, W_ - 14), (404, W_ - 2)], 3.2, 6.0, I["path"], seed=34, stones=False, lt=lt)
    s.p(path([(398, W_ - 1), (430, W_ - 1), (430, W_ + 2.6), (398, W_ + 2.6)]), I["house"]["wood_sh"])   # landing stage
    for px_ in (402, 414, 426):
        s.rect(px_ - 1.2, W_ + 2, 2.4, 4, I["house"]["deep"])
    smokes = []
    houses = [  # (x, ground y, w, storeys, facing, stadel)
        (205, WATER - 26, 30, 2, 1, True),
        (250, WATER - 30, 38, 2, 1, False),
        (300, WATER - 36, 34, 3, 1, False),
        (430, WATER - 30, 36, 2, -1, False),
        (475, WATER - 22, 28, 2, -1, True),
    ]
    for (hx, hy, hw, st, fac, stadel) in houses:
        a = kf.chalet(s, hx, hy, hw, H_, lt, hrng, night=night, storeys=st, facing=fac, stadel=stadel)
        if not stadel:
            smokes.append(a)
    sp = kf.church(s, 372, WATER - 40, 46, H_, lt, hrng, night=night)
    # one stone pine in front of the cluster, one larch at its end (trees mostly behind, one in front)
    kf.conifer(s, 520, WATER - 8, 44, I["forest"], lt, random.Random(83), kind="arolla")
    kf.conifer(s, 160, WATER - 18, 40, I["larch"], lt, random.Random(84), kind="larch")
    # Swiss flag on its pole by the church
    fx_, fgy = 345, WATER - 42
    s.rect(fx_ - 1.3, fgy - 64, 2.6, 64, I["pole"])
    with galib.mark(s, "swiss-flag", "flags"):
        s.rect(fx_ + 1.3, fgy - 64, 18, 18, I["flag_r"])
        s.rect(fx_ + 8.5, fgy - 60.4, 3.6, 10.8, I["flag_w"])
        s.rect(fx_ + 4.9, fgy - 56.8, 10.8, 3.6, I["flag_w"])
    # chimney smoke (day: soft drifts leaning downwind) / lamps at night beside lit houses
    with galib.mark(s, "chimney-smoke", "smoke"):
        for k, (ax, ay) in enumerate(smokes[:2]):
            r_ = random.Random(90 + k)
            x_, y_ = ax + 8, ay - 4
            pts_l, pts_r = [], []
            for j in range(7):
                u = j / 6
                cx_ = x_ + 20 * u ** 1.6 + 2.0 * math.sin(u * 7 + k)
                cy_ = y_ - 26 * u
                w_ = 1.4 + 2.6 * u
                pts_l.append((cx_ - w_, cy_))
                pts_r.append((cx_ + w_ * 0.8, cy_ + 1.5))
            s.p(smooth_path(pts_l + pts_r[::-1]), I["smoke_sh"])
    if night:
        with galib.mark(s, "village-lamps", "lights"):
            for (lx, ly) in ((228, WATER - 22), (402, WATER - 30)):
                s.rect(lx - 0.9, ly - 14, 1.8, 14, H_["deep"])
                galib.glow(s, lx, ly - 15, 9, "#ffcf6a", 0.28, steps=2)
                s.rect(lx - 2, ly - 17, 4, 4, "#ffcf6a")
        with galib.mark(s, "window-reflections", "glints"):
            for (hx, hy, hw, st, fac, stadel) in houses:
                if not stadel:
                    s.rect(hx - 3, WATER + 8 + (WATER - hy) * 0.6, 6, 3, "#c8a050")
    with galib.mark(s, "rowing-boat", "boats"):
        bx_, by_ = 470, WATER + 16
        s.p(path([(bx_ - 16, by_ - 3), (bx_ + 16, by_ - 3), (bx_ + 11, by_ + 2.5), (bx_ - 12, by_ + 2.5)]), I["house"]["wood_lit"])
        s.p(path([(bx_ - 16, by_ - 3), (bx_ + 16, by_ - 3), (bx_ + 15, by_ - 1.2), (bx_ - 15, by_ - 1.2)]), I["house"]["wall_lit"])
        s.p(path([(bx_ - 11, by_ + 3.5), (bx_ + 10, by_ + 3.5), (bx_ + 8, by_ + 5), (bx_ - 9, by_ + 5)]), c["lake_tint"])
    # shore lip strip over the feet of the shelf (wet stones and turf at the waterline)
    lip = [(80, WATER + 3)] + [(x, WATER - 1 - 2.5 * abs(math.sin(x / 9.0))) for x in range(90, 571, 6)] + [(570, WATER + 3)]
    s.p(path(lip), I["crag_deep"])
    for k, (x_, rr_) in enumerate([(118, 5.2), (128, 3.6), (236, 4.8), (318, 5.6), (330, 3.6), (309, 3.4), (452, 4.6), (538, 5.0)]):
        r_ = random.Random(200 + k)
        kf.stone(s, x_, WATER + 1.5, rr_,
                 dict(lit=I["path"]["stone_lit"], mid=I["path"]["stone"], shade=I["path"]["stone_sh"]), lt, r_)
    # the right shore lip
    s.p(path([(1010, WATER + 3), (1030, WATER - 1), (1300, WATER - 2), (1300, WATER + 3)]), I["crag_deep"])

    # ================================================================ NEW: the near shore (foreground meadow)
    shore = [(-10, 852), (250, 862), (600, 878), (900, 890), (1300, 900)]
    def shore_y(x):
        for (xa, ya), (xb, yb) in zip(shore, shore[1:]):
            if xa <= x <= xb:
                return ya + (yb - ya) * (x - xa) / (xb - xa)
        return shore[-1][1]
    # wet-stone shoreline under the turf edge
    s.p(path([(x, shore_y(x) - 2 + 2 * math.sin(x / 7.0)) for x in range(-10, 1311, 10)] + [(1310, 990), (-10, 990)]),
        I["crag_deep"])
    # shore stones in clusters (a big one with 1-2 small neighbours), uneven gaps: never a dotted row
    sr = random.Random(300)
    xs_ = []
    x_ = sr.uniform(0, 30)
    while x_ < 1300:
        xs_.append((x_, sr.uniform(5.0, 7.5)))
        for _ in range(sr.randint(0, 2)):
            xs_.append((x_ + sr.choice((-1, 1)) * sr.uniform(8, 14), sr.uniform(3.4, 4.6)))
        x_ += sr.uniform(60, 170)
    for k, (x_, rr_) in enumerate(xs_):
        r_ = random.Random(300 + k)
        kf.stone(s, x_, shore_y(x_) + 1, rr_, dict(lit=I["path"]["stone_lit"], mid=I["path"]["stone"],
                                                                   shade=I["path"]["stone_sh"]), lt, r_)
    s.p(path([(x, shore_y(x) + 3 + 2.5 * math.sin(x / 13.0) + 1.5 * math.sin(x / 5.0)) for x in range(-10, 1311, 8)]
             + [(1310, 990), (-10, 990)]), I["turf"])
    # turf bands by nearness (lit swell, mid, darker foot)
    s.p(smooth_path([(-10, 905), (400, 920), (800, 935), (1310, 945)], close=False) + " L1310,990 L-10,990 Z", I["turf2"])
    # broad lit swells in the turf (big soft shapes: the foot stays calm but is never one flat field)
    if not night:   # at night the swell read as a pale puddle
        s.p(smooth_path([(240, 932), (420, 918), (640, 916), (860, 926), (980, 940), (700, 946), (420, 944)]), I["swell"])
    s.p(smooth_path([(-10, 945), (500, 955), (1310, 968)], close=False) + " L1310,990 L-10,990 Z", I["turf3"])
    # crayon texture growing with nearness (calm in the foot's middle: low-contrast ink)
    kf.ground_texture(s, -10, 1310, 870, 990, I["tex_dk"], seed=11, near_y=960, far_mark=(7, 2.6), near_mark=(14, 3.6),
                      density=0.4, clip_fn=lambda x, y: y > shore_y(x) + 6 and not (192 < x < 1088 and y > 858))
    kf.ground_texture(s, -10, 1310, 868, 940, I["tex_lit"], seed=12, near_y=960, far_mark=(7, 2.5), near_mark=(12, 3.2),
                      density=0.3, clip_fn=lambda x, y: y > shore_y(x) + 6 and not (192 < x < 1088 and y > 858))
    # the foot's middle: a calm, sparse, larger-grained crayon in a near-tone ink
    kf.ground_texture(s, 192, 1088, 880, 990, I["turf2"], seed=14, near_y=960, far_mark=(10, 2.8), near_mark=(18, 3.8),
                      density=0.10, clip_fn=lambda x, y: y > shore_y(x) + 8)
    # the near meadow's middle, articulated at near density but calm: tussocks with lit tops in near-tone inks
    # (steps under the edge threshold), bigger nearer, in loose drifts (never a grid), and quiet graded stones
    TK = dict(body=I["turf2"], top=I["tus_top"], sh=I["turf2"])
    TK3 = dict(body=I["turf3"], top=I["turf2"], sh=I["turf3"])
    mr = random.Random(900)
    for k in range(110):
        x_ = mr.uniform(170, 1110)
        y_ = mr.uniform(shore_y(x_) + 12, 988)
        t_ = (y_ - 880) / 108
        if mr.random() > 0.35 + 0.65 * abs(math.sin(x_ / 97.0 + 0.6 * math.sin(x_ / 41.0))):
            continue   # drift gaps
        kf.tussock(s, x_, y_, 10 + 26 * t_ * mr.uniform(0.7, 1.2), TK if y_ < 946 else TK3, lt, mr)
    # a few graded stones half sunk in the turf (low contrast: path greys and turf shade)
    SK = dict(lit=I["tex_lit"], mid=I["turf3"], shade=I["tex_dk"])
    for k in range(7):
        x_ = mr.uniform(200, 1100)
        y_ = mr.uniform(shore_y(x_) + 14, 980)
        kf.stone(s, x_, y_, 2.6 + 6 * (y_ - 880) / 108, SK, lt, mr)
    # flower drifts along the shore strip above the calm foot (gentian, campion), then the path edges
    for k, (xa, xb) in enumerate(()):   # (the shore strip lies in the calm foot: no bright drifts there)
        kf.flower_drift(s, xa, xb, shore_y((xa + xb) / 2) + 8, 3, I, seed=40 + k, n=14,
                        cols=[fl0 for fl0 in (I["flowers"][0], I["flowers"][2])] if not night else I["flowers"][:1], r=(1.8, 2.4))
    # the hikers' path along the shore, entering from the foot and running off toward the left
    kf.foot_path(s, [(110, 995), (150, 955), (215, 920), (310, 896), (430, 884), (540, 878), (640, 881)], 36, 7,
                 I["path"], seed=13, lt=lt, stones=False)
    # flower drifts (gentians blue, moss campion pink, white, yellow) in the middle-near turf
    fl = I["flowers"]
    kf.flower_drift(s, 20, 190, 884, 9, I, seed=21, n=22, cols=fl[:2], r=(2.2, 3.0))
    kf.flower_drift(s, 1090, 1230, 910, 8, I, seed=22, n=18, cols=[fl[0], fl[-1]], r=(2.2, 3.0))
    kf.flower_drift(s, 1020, 1100, 897, 6, I, seed=23, n=10, cols=fl[1:3] if not night else fl, r=(2.2, 3.0))
    # near rocks: faceted boulders at the sides (framing), smaller ones toward the middle
    R = I["rock"]
    kf.boulder(s, 70, 925, 120, 52, R, lt, random.Random(1), cracks=1)
    kf.boulder(s, 150, 905, 44, 20, R, lt, random.Random(2))
    kf.boulder(s, 1170, 948, 112, 46, R, lt, random.Random(3), cracks=2)
    kf.boulder(s, 1255, 930, 60, 30, R, lt, random.Random(4))
    # alpine cushions (moss campion pink, gentian blue, plain saxifrage) at the sides of the near meadow, bigger nearer
    cr_ = random.Random(800)
    for k in range(16):
        side = k % 2
        x_ = cr_.uniform(0, 185) if side == 0 else cr_.uniform(1095, 1250)
        y_ = cr_.uniform(shore_y(x_) + 14, 985)
        t_ = (y_ - 870) / 110
        fc = cr_.choice([fl[2], fl[0], None]) if not night else cr_.choice([fl[1], None])
        kf.cushion(s, x_, y_, 12 + 16 * t_, R, lt, cr_, flower=fc)
    # cotton grass clumps: big near the sides, smaller toward the middle
    for k, (x_, y_, h_, n_) in enumerate([(40, 952, 70, 5), (1100, 942, 74, 6), (1240, 905, 46, 4)]):
        kf.cotton_grass(s, x_, y_, h_, R, random.Random(400 + k), n=n_, lt=lt)
    # tufts scattered in the near turf (bigger near)
    tr = random.Random(500)
    for k in range(46):
        x_ = tr.uniform(-10, 1300)
        y_ = tr.uniform(shore_y(x_) + 10, 975)
        t = (y_ - 870) / 100
        if 240 < x_ < 1060 and y_ > 905:
            # the foot's middle: a few quiet tufts in near-tone inks (calm, but never an empty field)
            if tr.random() < 0.12:
                kf.tuft(s, x_, y_, 7 + 8 * t, dict(R, tuft_lit=I["turf2"], tuft_sh=I["turf3"]), lt, tr)
            continue
        kf.tuft(s, x_, y_, 6 + 12 * t, R, lt, tr)
    # life: two hikers walking up the shore path (day only), Eringer cows grazing on the far bench
    if not night:
        with galib.mark(s, "hikers", "people"):
            kf.hiker(s, 210, 934, 40, I["hiker"], lt, random.Random(700), facing=1, stride=0.6)
            kf.hiker(s, 248, 914, 37, dict(I["hiker"], coat="#2f5a8a", coat_sh="#1f3c60"), lt, random.Random(701),
                     facing=1, stride=-0.4)
    with galib.mark(s, "cows", "animals"):
        for j, (cx_, cy_, L_, f_, gz) in enumerate(((744, 757, 15, 1, True), (770, 754, 13, -1, False), (1050, 750, 13, 1, True))):
            kf.cow(s, cx_, cy_, L_, I["cow"], lt, random.Random(710 + j), facing=f_, grazing=gz)
    # the meadow's sides (outside the calm foot): graded stones and tufts, bigger nearer, so the near grain is finer
    # than the village behind it where the foot rule allows
    sq = random.Random(820)
    for k in range(34):
        side = k % 2
        x_ = sq.uniform(0, 188) if side == 0 else sq.uniform(1092, 1275)
        y_ = sq.uniform(shore_y(x_) + 10, 988)
        t_ = (y_ - 862) / 126
        if sq.random() < 0.4:
            kf.stone(s, x_, y_, 2.8 + 7 * t_ * sq.uniform(0.6, 1.2),
                     dict(lit=I["path"]["stone_lit"], mid=I["path"]["stone"], shade=I["path"]["stone_sh"]), lt, sq)
        else:
            kf.tuft(s, x_, y_, 7 + 14 * t_, R, lt, sq)
    # framing stone pine at the right edge (Cardinaux: an articulated dark framing silhouette)
    F = I["forest"]
    FK = dict(lit=F["mid"], mid=F["shade"], shade=F["deep"], deep=I["crag_deep"], trunk=F["trunk"])
    kf.conifer(s, 1272, 978, 280, FK, lt, random.Random(600), kind="arolla", lean=-0.02)

    # ---- birds (motion) over the lake
    with galib.mark(s, "birds", "birds"):
        for (bx, by, bs) in ((930, 520, 8), (958, 508, 7), (985, 526, 6)):
            s.p(path([(bx - bs, by - bs * 0.2), (bx - bs * 0.45, by - bs * 0.55), (bx, by), (bx + bs * 0.45, by - bs * 0.55),
                      (bx + bs, by - bs * 0.2), (bx + bs * 0.45, by - bs * 0.3), (bx, by + bs * 0.32), (bx - bs * 0.45, by - bs * 0.3)]),
                I["bird"])
    return s.text()


if __name__ == "__main__":
    if not os.environ.get("GA_OUT"):
        sys.exit("export GA_OUT=<this night's renders/<slug>> first")
    galib.render_set(build, "matterhorn", hours=("noon", "night"), wall_mode="noon", frame=FRAME, out=os.environ["GA_OUT"],
                     layers=True, scratch="/Users/fmava/.hermes/cache/scratch/G-4/svg")
