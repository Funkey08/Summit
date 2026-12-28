"""The Matterhorn from the Riffelsee, as a golden-age travel poster (after Cardinaux's 1908 Zermatt poster).

Run: nice uv run --with numpy --with pillow --with skia-python python matterhorn.py
"""
import math
import random
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
import galib  # noqa: E402  (c2: motion marks + stepped halos)
from s3marks import mopen, mclose  # noqa: E402
from poster import (Svg, load_peak, ridge_pts, path, smooth_path, mirror, stars, render_all, cumulus, moon_path)

PEAK = load_peak("matterhorn")
DY = 40.0


def ymap(y):
    return y + DY


PAL = {
    "noon": dict(
        sky=[(0, "#1d3a8c"), (0.5, "#4f82c8"), (0.85, "#a9c9e4"), (1, "#dbe8ee")],
        far="#9db2d6", far_snow="#e9f0f9", far_shade="#c4d3ea",
        east="#a49c96", east_dark="#7f7772", east_snow="#fbf8f2", north="#3e4f8c", north_snow="#a8bce0",
        block="#5f5754", glacier="#eef3fa", glacier_shade="#bccbe6", foot="#56628c",
        crag="#26332f", crag2="#3a4a40", crag_rust="#6a4a34", crag_lichen="#7f8c70",
        slope="#8a6e40", slope2="#6e5632", lip="#7c6e58", lip2="#5d5244",
        lake=[(0, "#2e6a78"), (1, "#173f4c")], lake_tint="#174150", lake_a=0.42, streak="#c6e0ea",
        turf="#6f7a3a", turf2="#525d2c", turf3="#3c4622", boulder="#9aa09a", boulder2="#6f7672",
        tuft="#fbf8f0", stem="#c9b98a", train="#c8302a", twin="#f6efe0", hut="#f2ece0", hutwin=None, light="left"),
    "night": dict(
        sky=[(0, "#070a26"), (0.55, "#1a1d55"), (0.9, "#323475"), (1, "#3f3f80")],
        far="#2a2e66", far_snow="#7d86c2", far_shade="#565e9e",
        # G-s1 c4 (balance-c3 sev 3: the peak went navy and vanished into the sky): the moonlit (right) face is
        # a pale rock value well above the sky, the shade face a step darker than the sky behind it
        east="#191c48", east_dark="#12143a", east_snow="#5a62a2", north="#6a72b0", north_snow="#dde4fa",
        block="#0e1030", glacier="#9aa6d8", glacier_shade="#4a5290", foot="#1e2152",
        crag="#0b0d22", crag2="#12152e", crag_rust="#1b1a36", crag_lichen="#23264a",
        slope="#171838", slope2="#10112c", lip="#1c1d40", lip2="#121330",
        lake=[(0, "#1c2258"), (1, "#10143a")], lake_tint="#10143a", lake_a=0.45, streak="#f1e2ad",
        turf="#15173a", turf2="#101230", turf3="#0b0c26", boulder="#2a2c58", boulder2="#1c1e44",
        tuft="#9aa0d4", stem="#4a4a80", train="#3a1830", twin="#ffcf6a", hut="#2a2c5c", hutwin="#ffcf6a", light="right"),
    "dawn": dict(
        sky=[(0, "#2a2f7c"), (0.45, "#6f5c9e"), (0.8, "#e59a90"), (1, "#f7c38e")],
        far="#7a6fa6", far_snow="#f3c6b8", far_shade="#a493c0",
        east="#ea8a5c", east_dark="#c86a4e", east_snow="#ffe1c6", north="#4a4c90", north_snow="#9ea4d8",
        block="#b85a44", glacier="#f6cdbf", glacier_shade="#a99ccc", foot="#5a5690",
        crag="#1c1d3a", crag2="#2a2a4c", crag_rust="#4a2f3a", crag_lichen="#4e4c6a",
        slope="#6a4a4a", slope2="#4e3842", lip="#5e4a56", lip2="#433848",
        lake=[(0, "#5a5a9c"), (1, "#2a2d68")], lake_tint="#2a2d68", lake_a=0.4, streak="#ffd6b0",
        turf="#4e4a52", turf2="#3c3844", turf3="#2a2836", boulder="#8a7c8e", boulder2="#5c5268",
        tuft="#fff1e6", stem="#a88c8a", train="#c8302a", twin="#ffe0a0", hut="#ffe8d0", hutwin=None, light="left"),
}


def build(mode, W, H):
    BANNER = False  # c14: the summit banner cloud read as a sticker at every width tried; the clear sky reads cleaner
    c = PAL[mode]
    s = Svg(W, H)
    WATER = ymap(PEAK["water"]["y"])  # ~765
    sx, sy = min(ridge_pts(PEAK["layers"][2]["ridge"], ymap, tol=2.5), key=lambda p: p[1])
    banner = None

    s.rect(0, 0, W, WATER + 2, s.vgrad(c["sky"], 0, WATER))
    if mode == "night":
        moon = (1150, 262)  # eve c1: inside the reframed view (k 1.25 about y 700)
        with galib.mark(s, "stars", "stars"):
            stars(s, random.Random(12), 260, 600, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70
                  or (x < 512 and y < 427 and int(x * 7 + y * 13) % 4 != 0))   # c4: the title area keeps a few stars only
        galib.glow(s, *moon, 112, "#c9c3ef", 0.3, steps=3)  # c2: stepped crisp rings, no soft glow
        galib.moon(s, {"moon": "#fbf3d6"}, *moon, r=40, phase=0.5, tilt=180)  # G-s1 c5: a half moon lit from the right (set stamp: one crescent/disc everywhere)
    if mode == "noon" and BANNER:
        # (c14: off, read as a sticker) a banner cloud in the summit's lee (right): a soft body hugging the summit that tears into ragged
        # strands downwind; three layered values (lit top, white body, blue-grey underside), no blur
        br = random.Random(23)
        parts = []
        for k, (dy0, ln, wd, drop, col, op) in enumerate([
                (30, 230, 20, 20, "#c7d3ea", 0.95), (18, 300, 22, 10, "#f7f4ec", 0.95), (10, 180, 13, -6, "#ffffff", 0.9),
                (40, 150, 10, 30, "#c7d3ea", 0.7), (24, 380, 6, 16, "#f7f4ec", 0.55)]):
            x0, y0 = sx + 2, sy + dy0
            top, bot = [], []
            n = 10
            for j in range(n + 1):
                t = j / n
                x = x0 + ln * t
                y = y0 + drop * t ** 1.3 + 3 * math.sin(t * 6 + k)
                w = (wd * math.sin(math.pi / 2 * min(1.0, t * 2.5 + 0.15)) ** 0.6 * (1 - 0.7 * t)) * 0.42 + 0.7
                top.append((x, y - w * br.uniform(0.7, 1.15)))
                bot.append((x, y + w * br.uniform(0.4, 0.8)))
            parts.append(f'<path d="{smooth_path(top + bot[::-1])}" fill="{col}" fill-opacity="{op}"/>')
            for q in range(2):  # c13: torn-off wisps dropped (read as loose stickers); rng draws kept so strands stay put
                t0 = 1.04 + 0.15 * q + br.uniform(0, 0.06)
                wl = br.uniform(16, 34) * (1 - 0.3 * q)
        banner = "".join(parts)

    mark = s.mark()
    # far ranges (13-25 km): pale, snow-capped, the Cardinaux blue
    far = ridge_pts(PEAK["layers"][1]["ridge"], ymap, tol=3.0)
    fd = path(far + [(1600, WATER + 6), (0, WATER + 6)])
    s.p(fd, c["far"])
    fc = s.clip(fd)
    s.add(f'<g clip-path="url(#{fc})">')
    s.p(path([(x, y - 2) for x, y in far] + [(x, y + 18 + 10 * math.sin(x / 23.0)) for x, y in far[::-1]]), c["far_snow"])
    s.add("</g>")

    # ---- Matterhorn (layer 2), true ridge simplified into big facets
    ridge = PEAK["layers"][2]["ridge"]
    pts = ridge_pts(ridge, ymap, tol=2.5)
    S = min(pts, key=lambda p: p[1])
    sx, sy = S
    m = path(pts + [(1600, WATER + 6), (0, WATER + 6)])
    mc = s.clip(m)
    s.add(f'<g clip-path="url(#{mc})">')
    s.p(m, c["glacier"])
    # glacier shading bands on the shoulders (Theodul / Furgg glaciers)
    s.p(path([(0, 600), (300, 575), (520, 560), (640, 600), (700, 640), (0, 700)]), c["glacier_shade"])
    # c2: the foot band's top edge as lateral-moraine humps (a straight edge across the frame read as a ruled band)
    _f1 = [(x, (650 - 10 * x / 400 if x < 400 else 640 + 25 * (x - 400) / 300 if x < 700 else 665 + 35 * (x - 700) / 900)
            - 5 * abs(math.sin(x / 61.0 + 0.7)) - 2.5 * math.sin(x / 17.0)) for x in range(0, 1601, 8)]
    s.p(path(_f1 + [(1600, WATER + 6), (0, WATER + 6)]), c["foot"])
    # the pyramid: east face (lit, left of the Hornli ridge) and north face (shade, right)
    hornli = [(sx + 4, sy + 6), (sx + 40, sy + 70), (sx + 95, sy + 165), (sx + 160, sy + 262), (sx + 250, sy + 360), (sx + 330, sy + 420)]
    # g-details-a c3 (review-c2: a jagged hanging edge over a flat slab): the face's foot reaches DOWN in broad
    # buttress toes of different widths (cosine bumps, depth < half the width) with bays between, so the pyramid is
    # rooted in the valley instead of cut by one line; the toes are the face's own dark lower band
    def _mix0(a, b, t):
        a, b = a.lstrip("#"), b.lstrip("#")
        return "#" + "".join(f"{round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t):02x}" for i in (0, 2, 4))

    _TOES = [(350, 70, 26), (470, 50, 16), (600, 90, 34), (760, 60, 20), (880, 80, 30)]

    def _toes(x):
        d = 0.0
        for (tx, tw, td) in _TOES:
            u = (x - tx) / tw
            if abs(u) < 1:
                d += td * (0.5 + 0.5 * math.cos(math.pi * u))
        return d
    foot = [(sx + 330, sy + 420)] + [(x, 640 + 10 * math.sin(x / 31.0) + 6 * math.sin(x / 11.0) + _toes(x)) for x in range(int(sx + 230), 300, -12)] + [(300, 640)]
    # c13: the face's left end runs down the shoulder on a slant (a vertical cut at x 300 showed once the crag was lowered)
    east = path([(sx - 2, sy - 2)] + hornli[1:] + foot[1:] + [(170, 610), (40, 560), (40, sy)])
    north = path(hornli + [(sx + 560, 780), (1600, 780), (1600, sy - 10), (sx + 4, sy - 12), (sx - 6, sy - 12)])
    lit_e = c["light"] == "left"
    # c3: a scree/moraine apron under the east face, from its foot down into the moraine band, so the buttress toes
    # stand on ground (no glacier gap reading as a hanging curtain or arches); lit on the light's side, grained
    _apr = [(x, 640 + 10 * math.sin(x / 31.0) + 6 * math.sin(x / 11.0) + 4) for x in range(int(sx + 330), 290, -10)]
    _apr_d = path(_apr + [(290, 700), (int(sx + 400), 700)])
    s.p(_apr_d, _mix0(c["east_dark"], c["foot"], 0.55) if c["light"] == "left" else _mix0(c["north"], c["foot"], 0.5))
    _ag = random.Random(4242)
    _ac = s.clip(_apr_d)
    s.add(f'<g clip-path="url(#{_ac})">')
    for k in range(16):   # radial scree streaks of different lengths falling from the bays
        x0_ = _ag.uniform(300, sx + 320)
        y0_ = 640 + 10 * math.sin(x0_ / 31.0) + 6 * math.sin(x0_ / 11.0)
        L_ = _ag.uniform(18, 50)
        w_ = _ag.uniform(3, 7)
        s.p(path([(x0_ - w_ * 0.3, y0_), (x0_ + w_ * 0.3, y0_), (x0_ + w_ + L_ * 0.15, y0_ + L_), (x0_ - w_ + L_ * 0.15, y0_ + L_)]),
            _mix0(c["east"], c["foot"], 0.35) if k % 3 else _mix0(c["east_dark"], c["foot"], 0.3))
    s.add("</g>")
    s.p(east, c["east"])
    s.p(north, c["north"])
    # darker lower band of the east face and the hooked summit block
    s.p(path([(300, sy + 330), (sx + 160, sy + 262)] + hornli[4:] + foot[1:]), c["east_dark"])
    # c3: each buttress toe carries a lit flank on the light's side (moonlit at night), so the toes read as rock
    # buttresses in relief, not a dark scalloped curtain over the glacier
    _ts = -1 if c["light"] == "left" else 1
    _tl = _mix0(c["east_dark"], c["east"], 0.6) if _ts < 0 else _mix0(c["east_dark"], c["north"], 0.28)
    for (tx, tw, td) in _TOES:
        fy_ = lambda x: 640 + 10 * math.sin(x / 31.0) + 6 * math.sin(x / 11.0) + _toes(x)
        xs_ = [tx + _ts * tw * k / 8 for k in range(9)]
        outer_ = [(x_, fy_(x_)) for x_ in xs_]
        inner_ = [(x_ - _ts * tw * 0.12 * (1 - k / 8), fy_(x_) - td * 0.9 * (1 - k / 8) - 4) for k, x_ in enumerate(xs_)]
        s.p(path(outer_ + inner_[::-1]), _tl)
    s.p(path([(sx - 2, sy - 2), (sx - 40, sy + 62), (sx + 10, sy + 52), (sx + 40, sy + 70), (sx + 4, sy + 6)]), c["block"])
    # snow ledges: a few broad tapered near-horizontal bands broken by the rock ribs (c3 calm: fewer, thicker, wider
    # spaced -- the thin lattice read as a ruled stack of white slashes)
    rng = random.Random(31)
    ec = s.clip(east)
    s.add(f'<g clip-path="url(#{ec})">')
    # g-details-a: litho crayon grain down the east face's fall lines, under the snow ledges (one grain with the
    # redrawn foreground)
    import kit_posters as _kp

    # g-details-a c3 (review-c2: the same comma stroke repeated uniformly on face, hill and water read as a stamp):
    # the faces carry STRATA instead: long tapered bedding lenses of very different lengths and thicknesses, set in
    # bundles with wide quiet gaps between them (the Matterhorn's gneiss beds dip gently across the east face)
    def strata(d, box, ink, seed, slope, n, ln=(40, 220), th=(1.6, 4.5)):
        g = random.Random(seed)
        x0, y0, x1, y1 = box
        out = []
        bundles = [(g.uniform(x0, x1), g.uniform(y0, y1), g.uniform(40, 120)) for _ in range(max(3, n // 5))]
        for k in range(n):
            bx, by, br = bundles[k % len(bundles)]
            x = bx + g.uniform(-br, br)
            y = by + g.uniform(-br * 0.35, br * 0.35)
            L_ = g.uniform(*ln) * (0.4 + 0.6 * g.random() ** 0.5)
            a = math.atan(slope + g.uniform(-0.04, 0.04))
            out.append(_kp._lens(x, y, x + L_ * math.cos(a), y + L_ * math.sin(a), g.uniform(*th)))
        cid_ = s.clip(d)
        s.add(f'<g clip-path="url(#{cid_})">')
        s.p(" ".join(out), ink)
        s.add("</g>")
    strata(east, (0, sy + 40, sx + 300, sy + 470), c["east_dark"], 701, -0.17, 46)
    # g-details-a c4 polish (the Zmutt-side shoulder read as one flat plane at 2x): its lower slope steps one value
    # down under a broad buttressed edge (cosine bumps of different widths, depth < half the width), so the
    # shoulder has a lit upper band and a shaded lower band like the face beside it
    def _ry(xq):
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            if xa <= xq <= xb:
                return ya + (yb - ya) * (xq - xa) / max(1e-6, xb - xa)
        return pts[-1][1]
    _bumps = [(120, 90, 16), (215, 70, 11), (300, 110, 20), (420, 80, 13)]
    def _edge(xq):
        d = 46 + 8 * math.sin(xq / 41.0)
        for (bx, bw, bd) in _bumps:
            if abs(xq - bx) < bw / 2:
                d -= bd * 0.5 * (1 + math.cos(2 * math.pi * (xq - bx) / bw))
        return _ry(xq) + d
    _xs = list(range(60, 531, 6))
    s.p(path([(x_, _edge(x_)) for x_ in _xs] + [(530, 760), (60, 760)]), _mix0(c["east"], c["east_dark"], 0.55))
    # g-details-a c2: fewer, varied snow ledges, each seated on its rock step (the 30-odd identical lens slashes read
    # as pasted stickers): 9 ledges on a jittered grid, width 36-150, thickness 4-11, tilt following the strata
    def _mix(a, b, t):
        a, b = a.lstrip("#"), b.lstrip("#")
        return "#" + "".join(f"{round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t):02x}" for i in (0, 2, 4))
    lg = random.Random(731)
    lip = _mix(c["east"], c["east_snow"], 0.35)
    for k, (fx, fy) in enumerate([(0.52, 0.17), (0.30, 0.30), (0.68, 0.36), (0.18, 0.50), (0.50, 0.55),
                                  (0.80, 0.60), (0.33, 0.73), (0.62, 0.80), (0.12, 0.86)]):
        d = 60 + fy * 320                       # depth below the summit
        xl, xr = sx - d * 0.82, sx + d * 0.42   # the lit face's span at that depth
        x = xl + (xr - xl) * (fx + lg.uniform(-0.06, 0.06))
        y = sy + d + lg.uniform(-8, 8)
        w = lg.uniform(30, 60) + 70 * lg.random() ** 2 * (0.4 + fy)
        _bt = sy + 330 + (sy + 262 - (sy + 330)) * (x - 300) / max(1.0, (sx + 160) - 300)
        step = c["block"] if y > _bt - 4 else c["east_dark"]
        # g-details-a c4 (audit: ~10 identical white bars stacked like shelves): each ledge line breaks into 1-3
        # pieces of different length along its stratum with rock gaps, tilts differ, some pieces thin to streaks
        tl = lg.uniform(-0.3, -0.02)
        npc = lg.choice((1, 2, 2, 3))
        cuts = sorted(lg.uniform(0.15, 0.85) for _ in range(npc - 1))
        edges = [0.0] + cuts + [1.0]
        for q in range(npc):
            u0, u1 = edges[q] + (0.04 if q else 0.0), edges[q + 1] - (0.04 if q < npc - 1 else 0.0)
            wq = w * (u1 - u0) * lg.uniform(0.75, 1.0)
            if wq < 9:
                continue
            xq = x + w * u0
            yq = y + w * u0 * tl + lg.uniform(-3, 3)
            tq = (lg.uniform(2.6, 5.5) + 3 * fy) * (0.6 if q else 1.0)
            _kp.snow_ledge(s, xq, yq, wq, tl + lg.uniform(-0.05, 0.05), tq, c["east_snow"], c["block"], lip, 7310 + 10 * k + q)
    pass  # (no long gully wedge: it read as a sliver)
    s.add("</g>")
    nc = s.clip(north)
    s.add(f'<g clip-path="url(#{nc})">')
    # g-details-a: crayon grain on the shade face too (fall lines leaning down-right), under its snow bands
    _mk = [k_ for k_ in PAL if PAL[k_] is c][0]
    strata(north, (sx - 20, sy + 20, 1600, 780), dict(noon="#36467f", night="#6068a6", dawn="#40428a")[_mk], 702, 0.5, 40,
           ln=(50, 200), th=(1.8, 4.8))
    y = sy + 30
    g4 = random.Random(9071)
    while y < sy + 420:
        x = sx
        while x < sx + 560:
            w = rng.uniform(40, 150)
            t = rng.uniform(4, 14)
            if rng.random() < 0.65:
                # g-details-a c4 (stamp: every ice band was one parallelogram at one slope): each band has its own
                # tilt, a ragged top, a blunt or torn end, and some are short thick patches or long thin streaks
                kind_ = g4.random()
                tl_ = g4.uniform(0.06, 0.24)
                w_ = w * (0.45 if kind_ < 0.25 else (1.25 if kind_ > 0.8 else 1.0))
                t_ = t * (1.5 if kind_ < 0.25 else (0.55 if kind_ > 0.8 else g4.uniform(0.8, 1.1)))
                n_ = 5
                top_ = [(x + w_ * k / n_, y + w_ * k / n_ * tl_ - (g4.uniform(0, 2.2) if 0 < k < n_ else 0)) for k in range(n_ + 1)]
                bot_ = [(x + w_ * k / n_ + g4.uniform(-2, 2), y + w_ * k / n_ * tl_ + t_ * (1 - 0.75 * (k / n_) ** g4.uniform(0.8, 2.0)))
                        for k in range(n_, -1, -1)]
                s.p(path(top_ + bot_), c["north_snow"])
            x += w + rng.uniform(6, 30)
        y += rng.uniform(30, 48)
    s.add("</g>")
    # c2: moraine crests with humps (was a ruled line from 688 to 706; a pale crest strip read as a drawn rim)
    _f2 = [(x, 688 + 18 * x / 1600 - 6 * abs(math.sin(x / 83.0 + 2.1)) - 2 * math.sin(x / 23.0)) for x in range(0, 1601, 8)]
    s.p(path(_f2 + [(1600, WATER + 6), (0, WATER + 6)]), c["foot"])
    # g-details-a: the foot band carries a fine low-contrast crayon (far grain: finer, calmer than the near ground)
    _fd = path(_f2 + [(1600, WATER + 6), (0, WATER + 6)])
    _kp.crayon(s, _fd, (0, 680, 1600, WATER + 6), dict(noon="#4e5a86", night="#23265a", dawn="#524e88")[_mk], 703,
               step=9, ln=(14, 26), wd=3.0, slope=0.02, density=0.45)
    # the valley wedge under the pyramid: two moraine spurs closing in a V toward the lake (Zmutt side),
    # the near spur's lit flank and the gorge in shadow, so the foot band reads as land in depth
    s.p(path([(470, 684), (640, 690), (790, WATER + 6), (330, WATER + 6)]), c["glacier_shade"])
    s.p(path([(640, 690), (1120, 700), (980, WATER + 6), (790, WATER + 6)]), c["north"])
    s.p(path([(640, 690), (760, 720), (840, WATER + 6), (790, WATER + 6)]), c["east_dark"])
    # g-details-a: the moraine wedges carry the far crayon too (their big flat planes read as cut paper)
    _wd = path([(640, 690), (1120, 700), (980, WATER + 6), (790, WATER + 6)])
    _kp.crayon(s, _wd, (630, 680, 1120, WATER + 6), dict(noon="#36467f", night="#23265a", dawn="#40428a")[_mk], 704,
               step=10, ln=(10, 30), wd=3.0, slope=0.35, density=0.55,
               fade=lambda x, y: 0.1 + 0.9 * max(0.0, math.sin(x / 47.0 - y / 23.0) * math.sin(x / 113.0 + 0.7)))
    # g-details-a c4 (audit: a flat blue slab with dash texture): the slab carries moraine structure: three lateral
    # moraine crests of different length curving down toward the lake, each a lit crest over its own shaded flank
    _mc = s.clip(_wd)
    s.add(f'<g clip-path="url(#{_mc})">')
    _lit_m = _mix(c["north"], c["north_snow"], 0.38)
    _sh_m = _mix(c["north"], c["block"], 0.45)
    for (mx0, my0, mx1, my1, mw) in [(700, 694, 905, WATER - 2, 13.0), (812, 697, 1040, 742, 10.0), (930, 699, 1100, 716, 7.0)]:
        pts_ = [(mx0 + (mx1 - mx0) * u, my0 + (my1 - my0) * u ** 1.25 + 3 * math.sin(u * 9.0 + mx0)) for u in [k / 14 for k in range(15)]]
        wid_ = [mw * math.sin(math.pi * min(1.0, 0.08 + u)) for u in [k / 14 for k in range(15)]]
        s.p(path([(x, y) for x, y in pts_] + [(x + 1.5, y + w_ * 1.3) for (x, y), w_ in reversed(list(zip(pts_, wid_)))]), _sh_m)
        s.p(path([(x, y) for x, y in pts_] + [(x - 0.5, y - w_ * 0.55) for (x, y), w_ in reversed(list(zip(pts_, wid_)))]), _lit_m)
    s.add("</g>")
    _wp = path([(470, 684), (640, 690), (790, WATER + 6), (330, WATER + 6)])
    _kp.crayon(s, _wp, (330, 680, 800, WATER + 6), dict(noon="#aebfdc", night="#434b88", dawn="#9d90c0")[_mk], 705,
               step=10, ln=(14, 28), wd=3.0, slope=-0.3, density=0.35)
    # g-details-a c3 (review-c2: the pyramid sat on a flat slab with ruler-straight edges): the face is ROOTED into
    # the valley: rock buttress spurs run down from the face foot through the foot band (each an asymmetric shoulder:
    # a long gentle lit flank and a short shaded drop, ending in a broad bay), pale talus aprons spill from the
    # gullies between them, already wide where they leave the rock, with a few radial streaks
    sp_r = random.Random(919)
    lit_sp = c["east"] if c["light"] == "left" else c["north"]
    sh_sp = c["east_dark"] if c["light"] == "left" else c["block"]
    tal = _mix(c["glacier_shade"], c["east"], 0.45)
    for (x0_, w_, dep) in []:   # c3: separate spur toes read as pasted grey humps; the face's own foot carries toes now
        yt = 640 + 10 * math.sin(x0_ / 31.0) + 6 * math.sin(x0_ / 11.0) - 2
        yb = yt + (WATER - yt) * dep
        ax = x0_ - w_ * 0.25
        if False:   # talus cones read as grey bullets/pyramids at app size (known pitfall): dropped
            s.p(smooth_path([(ax - 14, yt), (ax + 12, yt), (ax + 46, yb), (ax - 52, yb)]), tal)
        # the spur's toe: lit long flank + shaded short drop in the face's own darker tones, a low blunt step that
        # breaks the face foot's straight edge (never a tall wedge)
        lit_t = _mix(lit_sp, c["foot"], 0.45)
        sh_t = _mix(sh_sp, c["foot"], 0.45)
        cx_ = x0_ + w_ * 0.3
        crest = [(x0_ + 6, yt - 3), (cx_, yt + (yb - yt) * 0.45 + sp_r.uniform(-3, 3)), (cx_ + w_ * 0.35, yb - 2)]
        s.p(smooth_path([(x0_ - 10, yt), crest[0], crest[1], crest[2], (x0_ + w_ * 1.05, yb + 2), (x0_ - w_ * 0.2, yb + 2)]), lit_t)
        s.p(smooth_path([crest[0], crest[1], crest[2], (x0_ + w_ * 1.05, yb + 2), (x0_ + w_ * 0.8, yt + (yb - yt) * 0.4), (x0_ + w_ * 0.45, yt)]), sh_t)
    # lateral moraine crests curving down toward the lake (not ruled): two long low ridges with a lit crest
    for (pts_, inkk) in [([(260, 742), (420, 730), (600, 736), (760, 752)], c["glacier_shade"]),
                         ([(900, 748), (1040, 734), (1200, 738), (1380, 752)], _mix(c["north"], c["glacier_shade"], 0.5))]:
        s.p(smooth_path(pts_ + [(pts_[-1][0], pts_[-1][1] + 8)] + [(x, y + 9) for x, y in pts_[::-1]]), c["foot"])
        s.p(smooth_path(pts_ + [(x, y + 3.5) for x, y in pts_[::-1]]), inkk)
    s.add("</g>")  # layer 2
    if banner:
        s.add(banner)
        # c14: the billowing head (a cumulus lens) dropped and the strands thinned: the banner read as a sticker;
        # now a thin torn streamer in the summit's lee
        pass

    # Hornli hut and Hotel Belvedere at the foot of the ridge (a tiny lit speck at night)
    hx, hy = 880, ymap(517)
    # g-details-a c4 (audit: a lit rectangle hung on the ridge at night with no hut by day): the hut and its light
    # are left out in both modes (at this size the hut by day is a white speck on the ridge)
    if False and c["hutwin"]:
        s.rect(hx - 6, hy - 6, 12, 7, c["hut"])
    if False and c["hutwin"]:
        with galib.mark(s, "hornli-hut-light", "lights"):
            # c2: one warm window dash, no glow (a stepped glow around two square windows read as a face)
            s.rect(hx - 4.5, hy - 5, 9, 3, c["hutwin"])

    # alpine choughs wheeling in the summit's lee (noon only; birds are left out at night)
    if mode != "night":
        galib.birds(s, {"bird": "#1e1c26"}, [(1040, 336), (1072, 322), (1010, 356), (1098, 344)], s=7, name="choughs")
    # ==== g-details-a: ground, village and near details redrawn after real golden-age posters (kit_posters.py) ====
    import kit_posters as kp
    K = kp.INKS[mode]
    night = mode == "night"
    L = 1 if night else -1          # sun from the left at noon, the moon from the right at night
    lights, smokes = [], []

    def interp(pts_, x):
        for (xa, ya), (xb, yb) in zip(pts_, pts_[1:]):
            if xa <= x <= xb:
                return ya + (yb - ya) * (x - xa) / max(1e-6, xb - xa)
        return pts_[-1][1] if x > pts_[-1][0] else pts_[0][1]

    # ---- near ground (layer 3): lake lip, the left alp hill (was the Riffelhorn crag) and the right slope
    near = PEAK["layers"][3]["ridge"]
    npts = ridge_pts(near, ymap, tol=3.0)
    lip_y = WATER - 4
    lip = [(0, lip_y)] + [(x, lip_y - 6 - 5 * abs(math.sin(x / 47.0)) - 4 * (math.sin(x / 13.0) > 0.6)) for x in range(0, 1601, 12)] + [(1600, lip_y)]
    s.p(path(lip + [(1600, WATER + 3), (0, WATER + 3)]), c["lip"])
    s.p(path([(0, lip_y - 2)] + [(x, lip_y - 3 + 1.5 * math.sin(x / 9.0)) for x in range(0, 1601, 16)] + [(1600, WATER + 3), (0, WATER + 3)]), c["lip2"])
    ck = 0.45
    top_pts = [(x, WATER * (1 - ck) + y * ck) for x, y in npts if x <= 760]
    top_pts = [(0, top_pts[0][1])] + top_pts
    hill = top_pts + [(760, WATER + 3), (0, WATER + 3)]
    hd = path(hill)
    H_ = K["hill"]
    s.p(hd, H_[1])
    htop = lambda x: interp(top_pts, x)
    hc = s.clip(hd)
    s.add(f'<g clip-path="url(#{hc})">')
    # the sun-facing upper slope lit (a broad band hung from the crest), the lower flank toward the lake in shade
    lit_band = [(x, htop(x) - 2) for x in range(0, 761, 20)] + [(x, htop(x) + 34 + 18 * math.sin(x / 70.0)) for x in range(760, -1, -20)]
    s.p(smooth_path(lit_band), H_[0])   # the slope faces the moon too (right): moonlit at night
    s.p(smooth_path([(-10, WATER + 4), (-10, 640), (120, 660), (260, 690), (420, 715), (560, 735), (700, 748), (780, WATER + 4)]), H_[2])
    # alp clearings: pale meadow lenses between the stands
    for (ax, ay, aw, ah) in [(150, 600, 120, 22), (330, 655, 90, 16), (60, 540, 70, 14)]:
        s.p(smooth_path([(ax - aw / 2, ay), (ax - aw * 0.2, ay - ah * 0.7), (ax + aw * 0.3, ay - ah * 0.6), (ax + aw / 2, ay + ah * 0.2), (ax, ay + ah * 0.4)]), K["alp"][1])
    kp.crayon(s, hd, (0, 420, 770, 770), H_[3] if not night else H_[2], 801, step=10, ln=(8, 30), slope=0.32, density=0.62,
              fade=lambda x, y: 0.08 + 0.92 * max(0.0, math.sin(x / 61.0 + y / 37.0) * math.sin(y / 53.0 - x / 97.0 + 1.3)))   # c4: dashes in drifts, quiet pasture between (were an even pepper)
    s.add("</g>")
    # one rock outcrop breaking through the hill's lower face, in the hill's own dark inks (grey read as a tent)
    Kh = dict(K, rock=[H_[0], H_[2], H_[3], "#262e20" if not night else "#0c0e26"], lichen=[H_[0], H_[1]])
    kp.rock(s, 96, htop(96) + 150, 46, 18, Kh, 901, L, tufts=False, cracks=2, shadow=False)
    # forest stands of spruce and larch in bands along the hill, gullies left open
    # (forest stands are drawn after the mirror: their mirrored chevrons read as rows of V marks on the water)
    stands_hill = lambda: (
        kp.stand(s, 0, 300, lambda x: htop(x) + 70 + 0.05 * x, (16, 26), K["spruce"], K["trunk"], 811, L, gaps=[(110, 140), (220, 236)]),
        kp.stand(s, 230, 560, lambda x: htop(x) + 46, (13, 22), K["spruce"], K["trunk"], 812, L, gaps=[(330, 352), (450, 470)]),
        kp.stand(s, 20, 210, lambda x: htop(x) + 150, (18, 28), K["larch"], K["trunk"], 813, L, gaps=[(90, 112)]),
        kp.stand(s, 520, 700, lambda x: min(htop(x) + 30, WATER - 6), (14, 20), K["larch"], K["trunk"], 814, L, gaps=[(600, 618)], density=0.8))

    slope = [(1020, WATER + 3), (1090, WATER - 4), (1140, WATER - 11), (1185, WATER - 18)] + [(x, min(y, WATER - 14)) for x, y in npts if x >= 1200] + [(1600, WATER + 3)]
    sd = path(slope)
    s.p(sd, c["slope"])
    sc = s.clip(sd)
    s.add(f'<g clip-path="url(#{sc})"><path d="{path([(1000, 772), (1180, 740), (1400, 700), (1600, 660), (1600, 800), (1000, 800)])}" fill="{c["slope2"]}"/></g>')
    kp.crayon(s, sd, (1000, 640, 1600, 775), c["slope2"], 821, step=9, ln=(8, 16), slope=-0.2, density=0.6)
    for k, (rx, rw, rh) in enumerate([]):  # (slope stones read as tiny huts with a window; dropped)
        kp.rock(s, rx, WATER - 4 - (rx - 1020) * 0.08, rw, rh, K, 830 + k, L, tufts=False, cracks=1, shadow=False)

    def ry(x):
        i = min(400, max(0, int(round(x / 4))))
        return ymap(near[i])
    mopen(s, "gornergrat-train", "trains")
    # c3 (review-c2: the train read as a flat red bar): two cars in the posters' language: a curved pale roof with a
    # lit plane, the red body with a darker lower band, framed windows, a dark underframe on two bogies, a coupling,
    # and a pantograph on the lead car
    _tr_dark = _mix0(c["train"], "#1a1020", 0.45)
    _tr_lit = _mix0(c["train"], "#ffffff", 0.18)
    _roof = _mix0(c["twin"], "#8a8a98", 0.35) if c["light"] == "left" else _mix0(c["train"], "#8088c0", 0.4)
    _a0 = math.atan2(ry(1260) - ry(1150), 110)   # one track line for both cars (per-car angles read as a derailment)
    for k in range(2):
        tx = 1150 + k * 56
        ty = ry(1150) + 12 + math.tan(_a0) * 56 * k
        ang = math.degrees(_a0)
        body = (f'<path d="M0.5,-1.6 L0.5,-7.2 Q0.6,-8.6 2,-8.8 L32,-8.8 Q33.4,-8.6 33.5,-7.2 L33.5,-1.6 Z" fill="{c["train"]}"/>'
                f'<path d="M0.5,-3.2 L33.5,-3.2 L33.5,-1.6 L0.5,-1.6 Z" fill="{_tr_dark}"/>'
                f'<path d="M1.2,-8.8 Q2,-10.4 6,-10.6 L28,-10.6 Q32,-10.4 32.8,-8.8 Z" fill="{_roof}"/>'
                f'<path d="M1.2,-8.8 Q2,-10.4 6,-10.6 L17,-10.6 L17,-9.6 L4,-9.4 Z" fill="{_mix0(_roof, "#ffffff", 0.35)}"/>'
                f'<path d="M0.5,-7.0 L33.5,-7.0 L33.5,-6.4 L0.5,-6.4 Z" fill="{_tr_lit}"/>'
                + "".join(f'<rect x="{2.6 + j * 6.4:.1f}" y="-6.1" width="4.4" height="2.5" fill="{_tr_lit}"/>'
                          f'<rect x="{3.0 + j * 6.4:.1f}" y="-5.8" width="3.6" height="1.9" fill="{c["twin"]}"/>' for j in range(5))
                + f'<path d="M2,-1.6 L32,-1.6 L31,0 L3,0 Z" fill="#1c1a24"/>'
                + "".join(f'<circle cx="{bx:.1f}" cy="0.3" r="1.1" fill="#2a2830"/>' for bx in (5, 8, 26, 29))
                + (f'<path d="M14,-10.6 L18,-13.6 L22,-10.6 L21,-10.6 L18,-12.6 L15,-10.6 Z" fill="#2a2830"/>' if k == 0 else
                   f'<path d="M-3,-4 L0.5,-4 L0.5,-3.4 L-3,-3.4 Z" fill="#2a2830"/>'))
        s.add(f'<g transform="translate({tx:.1f},{ty:.1f}) rotate({ang:.1f}) scale(1.55)">' + body + "</g>")
    mclose(s)

    # ---- the Riffelsee mirrors everything above
    s.rect(0, WATER, W, H - WATER, s.vgrad(c["lake"], WATER, 920))
    # g-details-a c4 (audit: the reflection was pale hard-edged triangles of the lower flanks, not the peak under its
    # summit x~715; ref-1 shows the whole mirrored peak): squeeze the mirror so the reflected summit lands on the water
    # above the near bank, straight under the real one
    MK = (888.0 - WATER) / max(1.0, WATER - sy)
    _content = s.since(mark)
    _cid = s.clip(f"M0,{WATER} H{s.w} V{s.h} H0 Z")
    s.add(f'<g clip-path="url(#{_cid})"><g transform="translate(0,{WATER:.1f}) scale(1,{-MK:.4f}) translate(0,{-WATER:.1f})">'
          f'{_content}</g><rect x="0" y="{WATER}" width="{s.w}" height="{s.h - WATER}" fill="{c["lake_tint"]}" '
          f'fill-opacity="{c["lake_a"]}"/></g>')
    gid = s.uid("lg")
    s.defs.append(f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="0" y1="{WATER + 30}" x2="0" '
                  f'y2="{WATER + 150}"><stop offset="0" stop-color="{c["lake_tint"]}" stop-opacity="0"/>'
                  f'<stop offset="1" stop-color="{c["lake_tint"]}" stop-opacity="0.85"/></linearGradient>')
    s.rect(0, WATER + 30, W, H - WATER, f"url(#{gid})")
    if not night:   # sparse sun glints on the open water (marked; longer near, shorter far)
        galib.glints(s, {"glint": "#e6f0f4"}, 1170, WATER + 30, WATER + 130, 80, 200, 77, name="lake-glints", n=16)
    # g-details-a c2: wind lanes on the near water (Broders' Thonon water: a few irregular lighter patches, src-9):
    # broken tapered dashes, longer and wider toward the viewer, low contrast; never a full-width ruled stripe
    rl = random.Random(4417)
    ri = {"noon": "#3e6380", "night": "#222a5e", "dawn": "#4e4c8c"}.get(mode, "#3e6380")   # c2: dawn lanes in the violet water
    # c4: two calm lanes also cross the squeezed peak mirror (breaks its ruled facet edges, as wind does on Riffelsee)
    for (lx0, lx1, ly) in [(330, 760, 826), (560, 1060, 842), (210, 620, 856), (760, 1180, 862), (520, 1000, 797), (640, 1130, 811)]:
        x = lx0 + rl.uniform(0, 30)
        while x < lx1:
            t_ = max(0.2, (ly - 820) / 50.0)
            ln_ = rl.uniform(18, 46) * (0.8 + 0.8 * t_)
            th = 1.6 + 1.6 * t_
            yy = ly + rl.uniform(-2.5, 2.5) + 6 * math.sin(x / 140.0)
            s.p(path([(x, yy), (x + ln_ * 0.3, yy - th * 0.6), (x + ln_, yy), (x + ln_ * 0.55, yy + th * 0.5)]), ri)
            x += ln_ + rl.uniform(8, 40) * (2.5 if rl.random() < 0.2 else 1.0)
    stands_hill()

    # ---- the village shelf on the left shore, drawn after the mirror (its mirrored lens read as a flat green band);
    # a short dark ragged reflection of its bank seats it on the water
    A = K["alp"]
    s.p(path([(124, WATER + 1)] + [(x, WATER + 5 + 3 * abs(math.sin(x / 17.0)) + 2 * (math.sin(x / 7.0) > 0.4)) for x in range(130, 545, 9)] + [(546, WATER + 1)]), A[3])
    shelf_pts = [(118, WATER + 3), (150, 752), (192, 737), (262, 727), (392, 723), (472, 729), (522, 746), (548, WATER + 3)]
    shelf = smooth_path(shelf_pts)
    s.p(shelf, A[1])
    shc = s.clip(shelf)
    s.add(f'<g clip-path="url(#{shc})">')
    s.p(smooth_path([(140, 744), (192, 734), (262, 724), (392, 720), (472, 726), (520, 742), (470, 744), (360, 740), (250, 744)]), A[0] if not night else A[1])
    s.p(smooth_path([(400, 770), (470, 742), (520, 745), (560, 770)]), A[2])
    kp.crayon(s, shelf, (110, 715, 560, 770), A[2], 841, step=8, ln=(10, 18), slope=0.05, density=0.5)
    s.add("</g>")

    # ---- village: trees behind, two stepped rows of chalets, the church, a granary, walls, fences, a path
    S_, T_ = K["larch"], K["trunk"]
    for k, (tx, tb, th) in enumerate([(200, 736, 46), (226, 733, 34), (292, 729, 40), (384, 727, 52), (412, 728, 36), (470, 732, 44)]):
        kp.tiered_conifer(s, tx, tb, th, K["spruce"] if k % 3 == 1 else S_, T_, 860 + k, L, w=0.3)
    kp.stone_wall(s, 150, 520, lambda x: interp([(150, 754), (192, 742), (262, 738), (392, 736), (472, 740), (520, 750)], x) + 2, 4.5, K, 870)
    # g-details-a c4 (audit: five identical chalets): every house differs: a one-storey hut seen from the other side,
    # an old chalet under a darker weathered slab roof, a tall three-storey house with the smoke, a whitewashed stone
    # house turned the other way, a broad chalet with a lean-to woodshed; paths reach the doors
    def chalet_v(x, y, w, seed, storeys=2, flip=False, Kx=None, smoke=None):
        lt, sm = [], []
        if flip:
            s.add(f'<g transform="translate({2 * x + w:.1f},0) scale(-1,1)">')
        kp.chalet(s, x, y, w, Kx or K, seed, -L if flip else L, night, storeys, lt, sm)
        if flip:
            s.add("</g>")
        f_ = (lambda q: 2 * x + w - q) if flip else (lambda q: q)
        lights.extend((f_(a), b) for a, b in lt)
        if smoke is not None:
            smoke.extend((f_(a), b) for a, b in sm)
    K_old = dict(K, slab=[galib.mix(q, "#33302e", 0.3) for q in K["slab"]])
    K_stone = dict(K, timber=[K["mason"][0], K["mason"][1], K["mason"][2], K["mason"][3]])
    _pe = K["earth"][2] if not night else K["earth"][1]
    kp.path_ribbon(s, [(206, 757), (214, 746), (222, 736)], 5, 2.5, _pe)
    kp.path_ribbon(s, [(436, 761), (430, 748), (428, 736)], 5, 2.5, _pe)
    chalet_v(214, 733, 17, 871, storeys=1, flip=True)
    kp.church_z(s, 300, 729, 28, K, 872, L, night, lights)
    chalet_v(420, 733, 22, 873, storeys=2, Kx=K_old)
    kp.path_ribbon(s, [(352, WATER + 2), (343, 755), (332, 744), (318, 736), (314, 731)], 11, 3, K["earth"][2] if not night else K["earth"][1])
    chalet_v(170, 758, 27, 874, storeys=3, smoke=smokes)
    chalet_v(258, 759, 24, 875, storeys=2, flip=True, Kx=K_stone)
    kp.stadel(s, 372, 757, 15, K, 876, L)
    # the broad chalet's lean-to woodshed (slab roof sloping off its gable wall, stacked logs under it)
    _T, _S = K["timber"], K["slab"]
    s.p(path([(436, 761), (449, 761), (449, 748), (434, 752)]), _T[2])
    s.p(path([(431, 752.5), (450, 746), (450, 748.6), (432, 755)]), _S[1])
    for _k in range(4):
        s.circle(438.5 + (_k % 2) * 4.2, 758.6 - (_k // 2) * 3.6, 1.7, _T[0] if not night else _T[1])
    chalet_v(448, 760, 31, 877, storeys=2)
    kp.rail_fence(s, [(404, 763), (416, 762), (428, 761.5), (440, 761)], K, L, h=9)
    kp.tiered_conifer(s, 528, 762, 58, S_, T_, 879, L, w=0.32)  # one larch in front, at the shelf's end
    for k, (cx_, cy_) in enumerate(smokes):
        with galib.mark(s, f"chalet-smoke-{k}", "smoke"):
            kp.plume(s, cx_, cy_ + 2, 40, "#f4f1ea" if not night else "#6a6ea0", "#c9cfda" if not night else "#4a4e80", 880 + k, drift=1)
    if night and lights:
        # the lit windows again as one lights mark (twinkle in the app; the still is unchanged underneath)
        with galib.mark(s, "village-lights", "lights"):
            for (lx_, ly_) in lights:
                s.rect(lx_ - 1.5, ly_ - 1.5, 3.0, 3.0, K["winlit"])
        galib.streaks(s, {"glow": K["winlit"]}, [(x_, y_, 0.6) for x_, y_ in lights[::4]], WATER, name="village-streaks")
    # Swiss flag on a pole at the shelf's lake end
    roof_ = K["timber"][3]
    flag_r = "#d22a2a" if not night else "#4a2440"
    flag_w = "#ffffff" if not night else "#8a8cc0"
    fx_, fgy = 506, 750
    s.rect(fx_ - 1.2, fgy - 62, 2.6, 62, roof_)
    with galib.mark(s, "swiss-flag", "flags"):
        s.rect(fx_ + 1.4, fgy - 62, 18, 18, flag_r)
        s.rect(fx_ + 8.6, fgy - 58.4, 3.6, 10.8, flag_w)
        s.rect(fx_ + 5.0, fgy - 54.8, 10.8, 3.6, flag_w)

    if mode == "night":
        # STYLE 9: galib.moon_glitter (sparse scattered dashes in a cone), not the retired moon_path column; keep the
        # mark name so the app's motion layer is unchanged
        galib.moon_glitter(s, {"moon": c["streak"]}, 1160, WATER, WATER + 120, 95, n=11, spread=150, name="moon-path")  # c2: wider, fewer (a column of bars read as a ladder)

    # ---- near shore: a meadow bank rising to the left with crayon grain, a stone pine framing the corner,
    # faceted glacier-polished boulders, flower drifts and cotton grass; the middle of the foot stays calm
    Tf = K["turf"]
    shore = [(-10, 866), (220, 884), (520, 906), (820, 928), (1110, 948), (1610, 972)]
    bank = smooth_path(shore, close=False) + f" L1610,{H + 10} L-10,{H + 10} Z"
    s.p(bank, Tf[1])
    s.p(smooth_path([(-10, 912), (400, 942), (900, 975), (1610, 1000)], close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", Tf[2])
    s.p(smooth_path([(-10, 960), (500, 990), (1610, 1015)], close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", Tf[3])
    s.p(smooth_path([(-10, 866), (220, 884), (520, 906), (520, 911), (220, 891), (-10, 874)]), Tf[0] if not night else K["alp"][2])
    # g-details-a c2: a turf knoll rising into the right corner and a raised left corner (room for near detail
    # outside the calm foot; the masters' framing ground runs off two corners, ex-1 / src-8)
    rk = [(1010, 1000), (1075, 950), (1140, 908), (1210, 878), (1280, 856), (1360, 845), (1610, 840)]
    rshore = lambda x: interp(rk, x)
    s.p(smooth_path(rk, close=False) + f" L1610,{H + 10} L1010,{H + 10} Z", Tf[1])
    s.p(smooth_path([(1060, 1000), (1180, 930), (1300, 895), (1610, 880)], close=False) + f" L1610,{H + 10} L1060,{H + 10} Z", Tf[2])
    s.p(smooth_path([(1075, 949), (1140, 907), (1210, 877), (1280, 855), (1360, 844), (1360, 850), (1280, 861), (1210, 883),
                     (1140, 913), (1077, 954)]), Tf[0] if not night else K["alp"][2])
    # c2: crayon grain and a sedge lip on the knoll (its upper slope read as an empty olive field)
    _rkp = smooth_path(rk, close=False) + f" L1610,{H + 10} L1010,{H + 10} Z"
    kp.crayon(s, _rkp, (1010, 836, 1610, H + 10), Tf[0] if not night else K["alp"][2], 852, step=11, ln=(14, 26), slope=-0.28,
              density=0.6)
    kp.sedge_row(s, 1030, 1400, lambda x: rshore(x) + 1, Tf, 853, L, step=(12, 22), h=(6, 10))
    lk = [(-10, 838), (50, 844), (110, 858), (170, 876), (230, 892), (300, 905)]
    lshore = lambda x: interp(lk, x) if x < 300 else interp(shore, x)
    s.p(smooth_path(lk, close=False) + f" L300,{H + 10} L-10,{H + 10} Z", Tf[1])
    s.p(smooth_path([(-10, 838), (50, 844), (110, 858), (170, 876), (170, 881), (110, 863), (50, 849), (-10, 844)]),
        Tf[0] if not night else K["alp"][2])
    # rolling turf: hummocks with lit caps and cool shadow crescents (Broders), denser toward the near-left corner
    _sh = Tf[2] if not night else "#0c0e26"   # c2: the blue-grey crescents read as puddles
    for k, (hx_, hy_, hw_, hh_) in enumerate([(30, 905, 60, 10), (120, 930, 70, 11), (250, 950, 64, 9), (60, 958, 80, 12),
                                               (200, 918, 46, 7), (330, 940, 52, 7), (1150, 985, 70, 9)]):
        kp.hummock(s, hx_, hy_, hw_, hh_, Tf, _sh, 960 + k, L)
    kp.crayon(s, bank, (-10, 860, 1300, 1000), Tf[0], 851, step=12, ln=(16, 30), slope=0.07,
              density=0.75, fade=lambda x, y: max(0.0, 1 - x / 700.0))
    # the shore path along the bank, two walkers on it (poster scale, bigger than true)
    kp.path_ribbon(s, [(-10, 884), (160, 894), (330, 904), (470, 913), (600, 922)], 10, 3, K["earth"][2] if not night else Tf[2], edge=K["earth"][3] if not night else Tf[3])  # tapers out instead of a blunt end
    import kit_posters_africa as _ka   # c3: walkers seated on the path (soft path-shade shadows, wood staffs)
    _gsh = K["earth"][3] if not night else Tf[3]
    _stf = K["timber"][1] if not night else K["timber"][0]
    with galib.mark(s, "shore-walkers", "people"):
        if night:
            _ka.walker_seated(s, 420, 911, 34, "#4a4c80", "#30325e", "#14142e", "#8a86b0", 41, _gsh, _stf, facing=1, L=L, pack="#262850", hat="#262850")
            _ka.walker_seated(s, 452, 913, 31, "#5a4a70", "#3a3058", "#14142e", "#8a86b0", 42, _gsh, _stf, facing=1, L=L, pack="#262850", hat="#262850")
        else:
            _ka.walker_seated(s, 420, 911, 34, "#c8302a", "#8e2426", "#2e2a2a", "#e8c09a", 41, _gsh, _stf, facing=1, L=L, pack="#6a5a3a", hat="#3a3a40")
            _ka.walker_seated(s, 452, 913, 31, "#2e5a8a", "#1e3e66", "#2e2a2a", "#e8c09a", 42, _gsh, _stf, facing=1, L=L, pack="#7a6a44", hat="#6a4a2a")
    if night:   # the leading walker's lantern (a flat warm light with its handle, no glow; marks never nest)
        with galib.mark(s, "walker-lantern", "lights"):
            s.rect(427.6, 898.5, 1.6, 3.0, "#14142e")
            s.p(path([(425.6, 901.5), (431.4, 901.5), (430.8, 907.5), (426.2, 907.5)]), K["winlit"])
    # the stone pine framing the left corner
    # g-details-a c4 (audit: the padded clumps read as a Japanese/umbrella pine): a Zermatt larch in drooping tiers
    import kit_posters_alps as kpa
    kpa.larch_near(s, 74, 956, 310, K["larch"], K["trunk"], 861, L, w=0.4, tiers=14)
    kp.rock(s, 168, 906, 74, 40, K, 862, L, cracks=3)
    kp.rock(s, 248, 902, 34, 18, K, 863, L, cracks=1)
    kp.rock(s, 1196, 962, 150, 50, K, 864, L, tufts=False, cracks=3)
    kp.rock(s, 1112, 958, 54, 20, K, 865, L, tufts=False, cracks=1)
    kp.cairn(s, 1172, 918, 30, K, 869, L)   # a steinmann on the polished slab (the walkers' way-mark)
    if not night:   # (at night its new moonlit ink split the dark turf into specks: check.py 646 -> 831)
        kp.rock(s, 1266, 972, 62, 26, K, 868, L, tufts=True, cracks=2)
    for k, tx in enumerate((1098, 1128, 1236, 1278) if not night else ()):
        kp.tuft(s, tx, 966 + (k % 2) * 4, 9 + k % 3 * 2, Tf, 940 + k, L)
    if not night:
        kp.flowers(s, 1205, 968, 40, 6, [K["flowers"][3], K["flowers"][1]], 948, n=5)
    shore_y = lambda x: interp(shore, x)
    kp.sedge_row(s, -6, 186, shore_y, Tf, 871, L)
    fl = K["flowers"]
    kp.flowers(s, 110, 920, 90, 14, [fl[1], fl[0]], 866, n=10)
    kp.flowers(s, 230, 926, 70, 10, [fl[2], fl[3]], 867, n=7)
    kp.flowers(s, 30, 900, 50, 10, [fl[0], fl[1]], 868, n=6)
    for k, (tx, ty) in enumerate([(122, 898), (205, 912), (290, 904), (40, 878), (150, 940)]):
        kp.tuft(s, tx, ty, 10 + (k % 3) * 2, Tf, 890 + k, L)

    def cotton(bx, by, n, hgt, seed, scale=1.0):
        g = random.Random(seed)
        for k in range(3):
            galib.tussock(s, bx + (k - 1) * 30 * scale + g.uniform(-8, 8), by + g.uniform(2, 7), hgt * 0.5 * scale,
                          Tf[2], c["stem"] if night else Tf[3], seed * 10 + k, culture="alpine")
        for _ in range(n):
            x0 = bx + g.uniform(-40, 40) * scale
            y0 = by + g.uniform(-2, 6)
            a = g.uniform(-0.22, 0.26)
            h = hgt * g.uniform(0.5, 0.82) * scale
            tx, ty = x0 + math.sin(a) * h, y0 - h
            sw = 1.1 * scale
            s.p(path([(x0 - sw, y0), (tx - sw * 0.6, ty), (tx + sw * 0.6, ty), (x0 + sw, y0)]), c["stem"])
            r = 4.6 * scale * g.uniform(0.85, 1.15)
            d = 1 if a > 0 else -1
            # c2: a tousled cotton tuft, not a ball: 5 small drooping wisps fanning down-wind from the tip (lit
            # white tops, a cream-grey underside wisp), the head longer than wide (the circles read as lollipops)
            for j in range(5):
                u = (j - 2) / 2.0
                wx = tx + d * r * (0.35 + 0.25 * j / 4) + u * r * 0.55
                wy = ty + r * (0.15 + 0.5 * abs(u))
                ln = r * g.uniform(1.4, 2.0)
                ww = r * g.uniform(0.38, 0.5)
                ink = c["tuft"] if j < 4 else (K["mason"][2] if not night else K["mason"][1])
                s.p(smooth_path([(tx + u * r * 0.25, ty - r * 0.35), (wx + ww, wy - ln * 0.2), (wx + d * ln * 0.25, wy + ln * 0.55),
                                 (wx - ww, wy + ln * 0.1)]), ink)
            s.p(smooth_path([(tx - r * 0.5, ty - r * 0.2), (tx, ty - r * 0.75), (tx + r * 0.5, ty - r * 0.2), (tx, ty + r * 0.35)]), c["tuft"])
    cotton(330, 916, 5, 70, 1, 1.0)
    cotton(1240, 925, 4, 60, 3, 0.9)
    # g-details-a c2: the near corners as finely drawn as the village (outside the calm bottom-centre strip):
    # graded hummocks, flower drifts, stones and dash tufts growing toward the viewer; the path gets edges
    _bot = 962
    kp.near_meadow(s, -10, 205, lambda x: lshore(x) + 8, _bot, K, 9101, L, night)
    kp.near_meadow(s, 1090, 1300, lambda x: rshore(x) + 6, _bot, K, 9102, L, night)
    # g-details-a c4 (audit: the bottom centre between the corners was a flat empty green band): sparse, low drifts
    # of flowers, a few dash tufts and two small seated stones at uneven spacing (objects, no stripe across the foot)
    _fl = K["flowers"]
    for k_, (fx_, fy_, fw_, fn_) in enumerate([(468, 946, 46, 6), (705, 957, 30, 4), (884, 941, 52, 7), (1010, 952, 26, 3)]):
        kp.flowers(s, fx_, fy_, fw_, 7, [_fl[k_ % 4], _fl[(k_ + 1) % 4]], 9300 + k_, n=fn_)
    for k_, (tx_, ty_) in enumerate([(402, 944), (437, 958), (560, 950), (650, 962), (790, 946), (955, 960), (1046, 944)]):
        kp.tuft(s, tx_, ty_, 7 + (ty_ - 940) * 0.25, Tf, 9320 + k_, L)
    kp.rock(s, 612, 956, 30, 11, K, 9340, L, tufts=True, cracks=1)
    kp.rock(s, 930, 949, 18, 7, K, 9341, L, tufts=True, cracks=0)
    cotton(70, 990, 4, 84, 5, 1.15)
    cotton(1150, 985, 3, 76, 7, 1.1)
    return s.text()


if __name__ == "__main__":
    t = render_all(build, "matterhorn", "dawn", frame=(1.25, 700))  # eve c1: summit to ~56% of the width
    print("mean s", sum(t) / len(t))
