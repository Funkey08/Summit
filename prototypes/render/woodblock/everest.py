"""Mount Everest from Kala Patthar, as a shin-hanga print after Hiroshi Yoshida's Himalaya series (1931).

Run: nice uv run --with numpy --with pillow python prototypes/render/woodblock/everest.py
Writes everest-h12.00-app.png (noon), everest-h21.00-app.png (moonlit night) and
wallpaper/everest.png (sunset alpenglow) into the night folder.

Layers (from the peak data, 1600x900 frame): layer 2 = Changtse (x~180) and Everest (756, 244);
layer 3 = the nearer West Shoulder (x~620, y~320) and Nuptse (1292, 230). The Khumbu valley is filled
with a flat sea of cloud (references/everest/notes.md, ref-4), the near crest of Kala Patthar carries
the cairn with prayer flags (ref-5, ref-6), and a wind plume streams off the summit (ref-1).
"""
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import woodblock as wb  # noqa: E402

D = wb.load_peak("everest")
L1, L2, L3 = (np.array(D["layers"][i]["ridge"], dtype=float) for i in (1, 2, 3))
XS = np.arange(401) * 4.0
# Poster balance (lead review c4): Everest must be the highest, clearly attached mass. Raise its summit
# pyramid out of the Lhotse-Nuptse wall line (a cosine bump about the summit, true shape kept) and lower the
# nearer Nuptse wall toward the cloud sea so it no longer towers over Everest at the right edge.
_BUMP = 62.0 * np.clip(np.cos(np.clip((XS - 756.0) / 300.0, -1, 1) * math.pi / 2), 0, 1) ** 1.6
L2 = L2 - _BUMP
_f = np.interp(XS, [960.0, 1160.0], [1.0, 0.76])
L3 = 640.0 - (640.0 - L3) * _f
SX, SY = 756.0, 244.0 - 62.0
SEA = 632.0  # top of the cloud sea in the Khumbu valley

PAL = {
    "noon": dict(sky0="#1d2f78", sky1="#c9d9ea", far="#c6d2e6", far2="#a9b8d4", snow="#fbfbf6", snowsh="#9fb1d8",
                 snowsh2="#7085b8", rock="#3a3442", rock2="#5a4e52", band="#b49a72", key="#4a5a90", flute="#c3cee4",
                 gap="#7686b2", cloud="#ffffff", cloudsh="#cdd7ea", cloudsh2="#8494bf", crest="#3b3536", crest2="#5a5050",
                 crestkey="#1c1a22", flags=["#2f6fb8", "#f4f1e6", "#c8402e", "#3f8a4c", "#e6b93a"], pole="#2a2424"),
    # c13 (audit c12: the night kept the day's snow values): shade faces two steps deeper, only the
    # moon-facing planes stay pale
    "night": dict(sky0="#070b26", sky1="#2c3d78", far="#34437a", far2="#26325f", snow="#cfd8ee", snowsh="#4a5a92",
                  snowsh2="#2c3868", rock="#141830", rock2="#1e2440", band="#8a88ac", key="#28335e", flute="#9aaad0",
                  gap="#26326a", cloud="#6f80b2", cloudsh="#4a5b90", cloudsh2="#33427a", crest="#0e1124", crest2="#181c36",
                  crestkey="#05060f", flags=["#2a3e78", "#8a90b4", "#5a3050", "#2a4a58", "#6a6050"], pole="#05060f"),
    "dusk": dict(sky0="#2a2f6e", sky1="#f3b98e", far="#c9a3b6", far2="#a68aa8", snow="#ffe1c8", snowsh="#9f93bf",
                 snowsh2="#7c74a6", rock="#4a3040", rock2="#73464a", band="#c4977c", key="#5a4a78", flute="#e9c3b8",
                 gap="#9c7f9e", cloud="#fbd9c6", cloudsh="#d6a2ae", cloudsh2="#a97f9c", crest="#2e2630", crest2="#4a3a40",
                 crestkey="#14101a", flags=["#2f5aa0", "#f1e2d0", "#c0402e", "#3a7a50", "#e0a43a"], pole="#1c1618"),
}

# peaks and their shaded (north-west, left) flanks: (peak x, peak y, base-of-spine x, left limit x, layer)
SPINES = [(180, 410, 150, -10, 2), (SX, SY, 700, 300, 2), (620, 320, 560, 330, 3), (1292, 330, 1210, 1010, 3)]


def pts(r, x0=-20, x1=1620):
    return [(x, float(np.interp(x, XS, r))) for x in np.arange(x0, x1 + 0.1, 4.0)]


def layer_mask(v, r, bottom=900):
    return v.mask([pts(r) + [(1620, bottom), (-20, bottom)]])


def shade_poly(px, py, bx, lx, r):
    """The face turned away from the sun: between the peak's spine (peak -> base) and the left saddle,
    whose edge runs down from the saddle (no vertical cut lines)."""
    xs = np.arange(lx, px, 4.0)
    ys = np.interp(xs, XS, r)
    i = int(np.argmax(ys))
    sx, sy = float(xs[i]), float(ys[i])
    # the spine is a ragged arete: a stepped line with buttress kinks, not a straight beam
    rng = np.random.default_rng(int(px))
    spine = [(px, py)]
    n = 12
    for k in range(1, n + 1):
        t = k / n
        x = px + (bx - px) * t + (1 if k % 2 else -1) * rng.uniform(8, 34) * math.sin(t * math.pi) ** 0.5
        spine.append((x, py + (900 - py) * t ** 1.1))
    # the far edge runs down from the saddle as a second ragged arete
    edge = []
    ex = sx + 0.35 * (900 - sy)
    for k in range(n, -1, -1):
        t = k / n
        edge.append((sx + (ex - sx) * t + (1 if k % 2 else -1) * rng.uniform(6, 26) * math.sin(t * math.pi) ** 0.5,
                     sy + (900 - sy) * t))
    return [(sx - 2, sy - 30), (px, py - 30)] + spine + edge


def arete_rock(v, px, py, bx, m, col, alpha=0.7):
    """Rock showing along a ridge's arete: the same zigzag spine as the shade edge (same seed), carved as a
    broken, tapering strip from just below the peak to about half way down."""
    rng = np.random.default_rng(int(px))
    n = 12
    spine = [(px, py)]
    for k in range(1, n + 1):
        t = k / n
        x = px + (bx - px) * t + (1 if k % 2 else -1) * rng.uniform(8, 34) * math.sin(t * math.pi) ** 0.5
        spine.append((x, py + (900 - py) * t ** 1.1))
    gr = np.random.default_rng(int(px) + 1)
    strips = []
    for (x0, y0), (x1, y1) in zip(spine[1:6], spine[2:7]):
        if gr.random() < 0.25:
            continue  # a gap where snow covers the arete
        w0 = gr.uniform(4, 9)
        strips.append([(x0 - w0 * 0.2, y0), (x0 + w0, y0 + 2), (x1 + w0 * 0.5, y1 - 4), (x1 - w0 * 0.1, y1 - 2)])
    v.fill(v.mask(strips) * m, col, alpha)


def flutes(v, r, x0, x1, col, seed, alpha, ymax, w=0.8):
    """Ice flutes: carved strokes running down the fall line from the ridge, irregular spacing and length."""
    rng = np.random.default_rng(seed)
    strokes = []
    x = x0
    while x < x1:
        y0 = float(np.interp(x, XS, r)) + rng.uniform(4, 12)
        L = rng.uniform(20, 120)
        lean = rng.uniform(-0.25, 0.25)
        pts_ = [(x + lean * L * t + math.sin(t * 3 + x) * 2, y0 + L * t) for t in np.linspace(0, 1, 6)]
        pts_ = [(a, min(b, ymax)) for a, b in pts_]
        if pts_[-1][1] - pts_[0][1] > 8:
            strokes.append(pts_)
        x += rng.uniform(8, 30)
    v.keyline(strokes, col, w, var=0.45, seed=seed, alpha=alpha * FLUTE_K, many=True)


FLUTE_K = 0.6  # c18e: flutes printed lighter (at full strength the faces read as scratched / rain-streaked)
PLUME_FAN = True  # c18g: the summit plume widens downwind and fades into the sky (False = c14 tapering streamer)


def rock_bands(v, r, x0, x1, col, seed, m, alpha=0.85):
    """Rock ribs showing through the ice: dark tapered spurs running down the fall line from the
    ridge, uneven spacing and length, some with a short side branch (Nuptse's ribbed wall)."""
    rng = np.random.default_rng(seed)
    polys = []
    x = x0
    while x < x1:
        top = float(np.interp(x, XS, r)) + rng.uniform(4, 30)
        L = rng.uniform(25, 120)
        w = rng.uniform(5, 16)
        lean = rng.uniform(-0.45, 0.35) * L
        wig = rng.uniform(-6, 6)
        # a wedge: broad where the rock breaks through high on the face, tapering into the ice below
        polys.append([(x - w * 0.3, top), (x + w, top + w * 0.3), (x + w * 0.5 + lean * 0.5 + wig, top + L * 0.5),
                      (x + lean + 1, top + L), (x + lean * 0.5 + wig - w * 0.3, top + L * 0.45)])
        if rng.random() < 0.3:
            bxx, byy = x + lean * 0.5 + wig, top + L * 0.5
            fl = L * rng.uniform(0.25, 0.45)
            polys.append([(bxx, byy), (bxx + 3, byy + 1), (bxx + fl * 0.4, byy + fl), (bxx + fl * 0.35 - 2, byy + fl * 0.95)])
        x += rng.uniform(26, 90)
    v.fill(v.mask(polys) * m, col, alpha)


def spurs(v, m, r, x0, x1, shade, light, seed, a_sh, a_lt):
    """Snow spurs rising out of the cloud sea (Yoshida's Himalaya prints): each spur is a tall wedge
    whose left flank is printed in the shade block and whose crest catches a light sliver, so the big
    lower faces break into buttresses of uneven width and height."""
    rng = np.random.default_rng(seed)
    sh, lt = [], []
    x = x0 + rng.uniform(0, 40)
    while x < x1:
        ridge = float(np.interp(x, XS, r))
        base = SEA + 30
        if base - ridge > 120:
            top = ridge + (base - ridge) * rng.uniform(0.28, 0.6)
            w = rng.uniform(50, 120)
            lean = rng.uniform(-0.15, 0.2) * (base - top)
            ax, ay = x + lean, top
            # the arete of the spur: a zigzag from the apex to the base
            n = 6
            ar = [(ax, ay)]
            for k in range(1, n + 1):
                t = k / n
                ar.append((ax + (x - ax) * t + (1 if k % 2 else -1) * rng.uniform(1.5, 5), ay + (base - ay) * t))
            left = (x - w * rng.uniform(0.45, 0.6), base)
            sh.append(ar + [left])
            lt.append([(px_ + 1.5, py_) for px_, py_ in ar[:4]])
            x += w * rng.uniform(0.7, 1.2)
        else:
            x += 40
    v.fill(v.mask(sh) * m, shade, a_sh)
    v.keyline(lt, light, 1.3, var=0.5, seed=seed + 3, alpha=a_lt * 2, many=True)


def flat_bank(v, cx, cy, w, h, seed, light, mid, shade, tiers=3):
    """Yoshida's Himalaya cloud: flat-bottomed tiers stacked like cut paper. Each tier is a long low slab
    with a cut-flat base, a gently undulating top and rounded ends; upper tiers are shorter and shifted.
    Printed light at the top -> mid at the base, with a shade slip under each upper tier."""
    rng = np.random.default_rng(seed)
    base = cy
    polys = []
    for k in range(tiers):
        tw = w * (1.0 - 0.3 * k) * rng.uniform(0.9, 1.05)
        th = h * (0.55 - 0.12 * k) * rng.uniform(0.85, 1.1)
        x0 = cx - tw / 2 + rng.uniform(-0.12, 0.12) * w * k
        ph, f = rng.uniform(0, 6.28), rng.uniform(2.2, 3.4)
        top = []
        for t in np.linspace(0, 1, 60):
            end = math.sin(math.pi * t) ** 0.45
            wave = 1 + 0.22 * math.sin(2 * math.pi * f * t + ph) + 0.08 * math.sin(2 * math.pi * 2.7 * f * t)
            top.append((x0 + tw * t, base - th * end * wave))
        polys.append((top + [(x0 + tw, base), (x0, base)], base, th))
        base = base - th * 0.62
    for k, (poly, b, th) in enumerate(polys):
        m = v.mask([poly])
        v.bokashi(m, light, b - th, mid, b, gamma=0.9)
        if k + 1 < len(polys):  # the shade slip the next tier casts on this one
            nb = polys[k + 1]
            xs_ = [q[0] for q in nb[0]]
            v.fill(m * v.mask([[(min(xs_) + 6, nb[1] - 1), (max(xs_) - 6, nb[1] - 1), (max(xs_) - 14, nb[1] + th * 0.22),
                                (min(xs_) + 14, nb[1] + th * 0.22)]]), shade, alpha=0.45)
    # the carved shade line along the flat base of the lowest tier
    poly0, b0, th0 = polys[0]
    xs_ = [q[0] for q in poly0]
    v.fill(v.mask([poly0]) * v.mask([[(min(xs_), b0 - th0 * 0.12), (max(xs_), b0 - th0 * 0.12), (max(xs_), b0 + 1),
                                       (min(xs_), b0 + 1)]]), shade, alpha=0.7)


def prayer_flags(v, p, strings, seed):
    rng = np.random.default_rng(seed)
    cols = p["flags"]
    for (x0, y0, x1, y1, sag) in strings:
        line = []
        for t in np.linspace(0, 1, 30):
            line.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + sag * 4 * t * (1 - t)))
        v.keyline(line, p["pole"], 0.7, var=0.1, seed=seed)
        n = int(math.hypot(x1 - x0, y1 - y0) / 9)
        for k in range(1, n):
            t = k / n
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t + sag * 4 * t * (1 - t)
            w, h = 6.0, rng.uniform(7, 9)
            sw = rng.uniform(-1.5, 2.5)  # the flag lifts in the wind
            v.fill(v.mask([[(x - w / 2, y), (x + w / 2, y), (x + w / 2 + sw, y + h), (x - w / 2 + sw, y + h)]]), cols[k % 5],
                   alpha=0.95)


def contour_wipe(v, m, xs, ys, stops, dvar=None):
    """c18: a graded wipe by depth below a contour (xs, ys) instead of by frame row: `stops` = [(depth, colour)]
    (piecewise smoothstep between stops), `dvar` stretches the depths per contour sample. A cloud tier shaded
    this way keeps its billow shape in its trough, so no ruled straight band appears between tiers."""
    a, sl = v._ab(m, 1.0)
    if a.size == 0:
        return
    X = v.cols_fx[sl[1]]
    Y = v.rows_fy[sl[0]]
    ty = np.interp(X, xs, ys)
    sc = np.interp(X, xs, dvar) if dvar is not None else np.ones_like(X)
    d = (Y[:, None] - ty[None, :]) / sc[None, :]
    col = np.empty(d.shape + (3,), np.float32)
    c_prev = wb.hexc(stops[0][1]) if isinstance(stops[0][1], str) else stops[0][1]
    col[:] = c_prev
    for (d0, c0), (d1, c1) in zip(stops[:-1], stops[1:]):
        a0 = wb.hexc(c0) if isinstance(c0, str) else c0
        a1 = wb.hexc(c1) if isinstance(c1, str) else c1
        t = np.clip((d - d0) / max(1e-3, d1 - d0), 0, 1)
        t = t * t * (3 - 2 * t)
        sel = d >= d0
        col[sel] = (a0[None, :] * (1 - t[sel][:, None]) + a1[None, :] * t[sel][:, None])
    v._comp(a, sl, col)


def draw(v, mode):
    p = PAL[mode]
    full = np.ones((v.H, v.W), dtype=np.float32)
    fw = v.W / v.s
    # --- sky: Yoshida's deep high-altitude blue wiped to pale at the horizon -------------
    v.bokashi(full, p["sky0"], v.fy0, p["sky1"], 640, gamma=0.75)
    if mode == "night":
        mx, my = 990.0, 112.0  # the moon on the right: the lit (east) faces face it
        v.radial(full, "#5468a6", mx, my, 20, 200, alpha=0.5)
        sr = np.random.default_rng(5)
        stars = [(sr.uniform(v.fx0, v.fx0 + fw), sr.uniform(v.fy0, 420)) for _ in range(160)]
        sky_top = np.minimum(L2, L3)
        stars = [s for s in stars if math.hypot(s[0] - mx, s[1] - my) > 80 and s[1] < np.interp(s[0], XS, sky_top) - 14]
        v.dots(stars[:100], "#e9ecf8", 0.8, alpha=0.8)
        v.dots(stars[100:], "#f2f2fa", 1.3, alpha=0.95)
        v.fill(v.ellipse_mask([(mx, my, 24, 24)]), "#f6efcf")
    if mode == "dusk":
        v.radial(full, "#ffcf9e", v.fx0 + fw * 0.05, 600, 40, 560, alpha=0.4)
    # high wispy cloud bank, upper left (room for a title stays above the summit)
    if mode != "night":
        pass  # c14 (lead review c13): open-sky flat cloud loaf removed, it read as a sticker
    # --- far range (layer 1) -----------------------------------------------------------------
    v.bokashi(layer_mask(v, L1), p["far"], 560, p["far2"], 680)
    # --- layer 2: Changtse and Everest --------------------------------------------------------
    m2 = layer_mask(v, L2)
    v.bokashi(m2, p["snow"], 240, p["snowsh"], 650, gamma=1.4)
    for px, py, bx, lx, lay in SPINES:
        if lay == 2:
            v.bokashi(m2 * v.mask([shade_poly(px, py, bx, lx, L2)]), p["snowsh"], py, p["snowsh2"], 620, alpha=0.95)
    # the black pyramid: the wind-scoured summit rock of the south-west face, bounded above by the true
    # ridge and below by a ragged edge that runs DOWN the face in rock ribs and snow gullies (attached to
    # the mountain, not a lid); the Yellow Band crosses it at a dip
    pl, pr = SX - 96, SX + 104
    top_edge = [(x, float(np.interp(x, XS, L2)) - 3) for x in np.arange(pl, pr + 0.1, 4.0)]
    br = np.random.default_rng(12)
    low_edge = []
    for x in np.arange(pr, pl - 0.1, -5.0):
        t = (x - pl) / (pr - pl)
        # a deep V: the rock triangle narrows down the south-west face; ribs (long) and gullies (short)
        vdepth = 150 * math.sin(math.pi * min(1.0, t ** 0.85)) ** 1.1
        rib = (9 * math.sin(x / 21.0 + 1.3) + 5 * math.sin(x / 8.3)) * math.sin(math.pi * t)
        y = float(np.interp(x, XS, L2)) + 3 + vdepth * 0.9 + rib
        low_edge.append((x, y))
    mp = v.mask([top_edge + low_edge]) * m2
    # c6 (lead review c5): the pyramid is no longer a dark cap. It is snow like its neighbours, split by
    # the summit spine into a lit east face and a shaded south-west face (the SPINES shade plane), with
    # the summit rock showing only as broken strata bands that dip gently across both faces.
    shade_side = v.mask([shade_poly(SX, SY, 700, 300, L2)]) * mp
    # c7 (lead review c6: thin strokes read as scratches): TWO broken rock bands with real thickness plus
    # the Yellow Band between them, each a few long blocks with ragged upper/lower edges that dip gently
    # to the right (the strata of the summit pyramid seen from Kala Patthar, ref-1/ref-5).
    lr = np.random.default_rng(13)
    strata = []
    # c8 (lead review c7: the short dark bands floated on the white pyramid as slashes): dropped. The summit
    # pyramid now carries ONE Yellow Band that runs from skyline edge to skyline edge (below).
    for dy, x0, x1, th0 in []:
        x = SX + x0 + lr.uniform(-4, 4)
        while x < SX + x1:
            w = min(lr.uniform(110, 190), SX + x1 - x + 6)
            if w < 70:
                break
            th = th0 * lr.uniform(0.8, 1.15)
            y0 = SY + dy + (x - SX) * 0.07
            top, bot = [], []
            for t in np.linspace(0, 1, 7):
                xx = x + w * t
                yy = y0 + w * t * 0.07
                taper = min(1.0, 4 * t, 4 * (1 - t)) ** 0.5  # blunt ends, not bars
                top.append((xx, yy + lr.uniform(-1.6, 1.6) * taper + (1 - taper) * th * 0.5))
                bot.append((xx, yy + th * (1 - 0.5 * (1 - taper)) * lr.uniform(0.9, 1.0)))
            strata.append(top + bot[::-1])
            x += w + lr.uniform(10, 22)
    shade_full = v.mask([shade_poly(SX, SY, 700, 300, L2)]) * m2
    # the Yellow Band: one ochre band, dipping gently right, that crosses the whole pyramid and is cut only
    # by the skyline on both sides (no blunt ends on the snow, so it reads as rock strata, not a sticker)
    # c9 (lead review c8: a thin even belt wrapped round the pyramid): broader, tilted more, and it fades
    # down into the face (graded wipe band -> snow) instead of a hard lower edge
    # c18 (lead goals c18: a flat tan strap pasted across the pyramid): a THIN rock stratum that follows the
    # faces -- its line bends down where it crosses the summit spine (a level layer on a convex arete), the
    # shaded south-west face prints it a value darker, and snow lying on its ledges and two gullies break it
    yb0, dip, th = SY + 70, 0.16, 16.0
    XSP = 748.0  # the spine at band height (shade_poly(SX, SY, 700, ...) at ~t 0.1)

    def band_y(x):
        vee = 9.0 * max(0.0, 1.0 - abs(x - XSP) / 70.0) ** 1.5  # c18: 14/90 tried: sagged, left a fleck
        return yb0 + (x - SX) * dip + vee

    def edge(step):
        x = SX
        while abs(x - SX) < 420 and float(np.interp(x, XS, L2)) < band_y(x) + th:
            x += step
        return x
    xl, xr = edge(-2.0) - 10, edge(2.0) + 10
    # the band as a few long pieces separated by snow gullies; thickness swells and thins along it
    segs, x = [], xl
    gaps = []  # c18b: a cut gap read as a dash; a slanted snow couloir is painted across the band below instead
    for gx, gw in gaps + [(xr + 50, 0.0)]:
        if gx - x > 8:
            segs.append((x, gx - gw / 2))
        x = gx + gw / 2
    polys = []
    for a, b in segs:
        top, bot = [], []
        for xx in np.arange(a, b + 0.1, 3.0):
            yy = band_y(xx)
            ta = 1.0 if a <= xl else min(1.0, (xx - a) / 14.0 + 0.5)
            tb = 1.0 if b >= xr else min(1.0, (b - xx) / 14.0 + 0.5)
            t_here = th * (0.8 + 0.22 * math.sin(xx / 23.0 + 0.7)) * min(ta, tb)
            top.append((xx, yy + 1.2 * math.sin(xx / 11.0) + lr.uniform(-0.6, 0.6)))
            bot.append((xx, yy + t_here + lr.uniform(-0.8, 0.8)))
        polys.append(top + bot[::-1])
    myb = v.mask(polys) * m2
    # c13: crisp printed block, no wipe. c18: lit face ochre rock, shade face a value darker (rock-violet)
    v.fill(myb, p["band"], alpha=0.85)
    v.fill(myb * shade_full, wb.mix(p["band"], p["snowsh2"], 0.55), alpha=1.0)
    # snow lying on the band's ledges: low white lenses notched into its top edge (shade tone on the shade face)
    sn = []
    for sx_, sw in []:  # c18: notched snow ledges read as square bite marks at 2x; the gully breaks it alone
        yy = band_y(sx_)
        sn.append([(sx_ - sw / 2, yy - 1), (sx_ + sw / 2, yy - 1), (sx_ + sw * 0.25, yy + th * 0.4),
                   (sx_ - sw * 0.2, yy + th * 0.35)])
    msn = v.mask(sn) * myb
    v.fill(msn, p["snow"])
    v.fill(msn * shade_full, p["snowsh"])
    # c18b: snow couloirs crossing the band along the fall line (narrow above, wider below, leaning downhill), so
    # the stratum is broken by snow the way gullies cut the real band; one on each face
    cou = []
    for cx_, w0, w1, lean in [(XSP + 66, 4.0, 8.0, 5.0), (XSP - 58, 3.0, 6.0, -4.0)]:
        yt, yb_ = band_y(cx_) - 6, band_y(cx_) + th + 6
        cou.append([(cx_ - w0 / 2, yt), (cx_ + w0 / 2, yt), (cx_ + lean + w1 / 2, yb_), (cx_ + lean - w1 / 2, yb_)])
    mco = v.mask(cou) * myb
    v.fill(mco, p["snow"])
    v.fill(mco * shade_full, p["snowsh"])
    # rock ribs running on down the face from the pyramid's foot into the snow, tapering, so the summit
    # rock is rooted in the mountain (not a cap set on it)
    rr = np.random.default_rng(17)
    ribs = []
    for xr, ln, wd in ():  # c5: tried rock ribs/wedges below the pyramid; they read as legs or ghosts
        y0 = float(np.interp(xr, [q[0] for q in low_edge[::-1]], [q[1] for q in low_edge[::-1]])) - 10
        lean = rr.uniform(-14, -4)
        ribs.append([(xr - wd / 2, y0), (xr + wd / 2, y0), (xr + lean + wd * 0.12, y0 + ln), (xr + lean - wd * 0.2, y0 + ln * 0.8)])
    v.bokashi(v.mask(ribs) * m2, p["rock2"], SY + 90, p["snowsh"], SY + 190, alpha=0.55)
    spurs(v, m2, L2, 20, 1000, p["snowsh2"], p["snow"], 26, 0.28, 0.1)
    flutes(v, L2, 40, 330, p["flute"], 21, 0.5, 600)
    flutes(v, L2, 830, 1000, p["snowsh2"], 22, 0.45, 600)
    v.keyline(pts(L2, -20, 1100), p["key"], 1.0, seed=1)
    # the wind plume off the summit (streams to the right, as in ref-1), a thin layered bokashi streak
    if mode != "night":
        # c13 (audit c12: a flat grey sausage): a thin wind-torn streamer that leaves the summit rock itself,
        # thins downwind and tears into a few ragged shreds with widening gaps (ref-1)
        prng = np.random.default_rng(91)
        # c14 (own check: the three detached shreds downwind read as flecks floating in the sky): one continuous
        # streamer from the summit rock that thins out to a fine tip, no loose pieces
        segs = [(0.0, 0.72)]
        span = 250.0  # c18f: 190 tried: still a ribbon, only shorter (not clearly better)
        shreds = []
        for a, b in segs:
            tt = np.linspace(a, b, 30)
            top, bot = [], []
            for t in tt:
                x = SX - 2 + t * span
                yc = SY + 4 - 16 * t + 5 * math.sin(t * 7.0)
                th = 13.0 * (1 - t) ** 0.9 * min(1.0, 0.25 + t / 0.12) + 1.5
                taper = min(1.0, (b - t) / 0.3 + 0.05)
                yc += 0 if t > 0.1 else (0.1 - t) * 40  # the root hugs the summit's lee slope
                top.append((x, yc - th * 0.45 * taper + prng.uniform(-0.8, 0.8)))
                bot.append((x + 3, yc + th * 0.55 * taper + prng.uniform(-1.2, 1.2)))
            shreds.append(top + bot[::-1])
        mpl = v.mask(shreds)
        if PLUME_FAN:
            # c18g: a real summit plume widens downwind and dissolves (ref-1): a fan that thickens away from the
            # summit, lit top, printed with a wipe that fades into the sky toward its end (no needle tip)
            top, bot = [], []
            for t in np.linspace(0.0, 1.0, 40):
                x = SX - 2 + t * span * 0.92
                yc = SY + 2 - 22 * t + 4 * math.sin(t * 6.0)
                yc += 0 if t > 0.1 else (0.1 - t) * 40
                th = 5.0 + 34.0 * t ** 0.9
                top.append((x, yc - th * 0.6 + 2.2 * math.sin(t * 23.0) + prng.uniform(-0.8, 0.8)))
                bot.append((x + 3, yc + th * 0.4 + prng.uniform(-1.0, 1.0)))
            mpl = v.mask([top + bot[::-1]])
            a_, sl_ = v._ab(mpl, 1.0)
            if a_.size:
                X_ = v.cols_fx[sl_[1]]
                u = np.clip((X_ - SX) / (span * 0.92), 0, 1)
                fade = 0.85 * (1 - u * u * (3 - 2 * u)) ** 1.3
                c0, c1 = wb.hexc(p["cloud"]), wb.hexc(p["cloudsh"])
                col = c0[None, :] * (1 - u[:, None]) + c1[None, :] * u[:, None]
                v._comp(a_ * fade[None, :], sl_, col[None, :, :])
        else:
            v.hbokashi(mpl, p["cloud"], SX, p["cloudsh"], SX + span, alpha=0.85)
            # a shade slip along the streamer's underside, only near the summit where it is thick
            v.fill(mpl * v.mask([[(SX, SY + 6), (SX + 110, SY - 10), (SX + 110, SY + 20), (SX, SY + 20)]]), p["cloudsh2"], alpha=0.35)
    # --- layer 3: West Shoulder and Nuptse, nearer, brighter ---------------------------------------
    m3 = layer_mask(v, L3)
    v.bokashi(m3, p["snow"], 230, p["snowsh"], 660, gamma=1.3)
    for px, py, bx, lx, lay in SPINES:
        if lay == 3:
            v.bokashi(m3 * v.mask([shade_poly(px, py, bx, lx, L3)]), p["snowsh"], py, p["snowsh2"], 640, alpha=0.95)
    # (the arete rock strips and Nuptse rock wedges read as slashes at app size: replaced by snow spurs)
    spurs(v, m3, L3, 560, 1620, p["snowsh2"], p["snow"], 36, 0.32, 0.12)
    flutes(v, L3, 1300, 1600, p["snowsh2"], 33, 0.75, 640, w=1.1)
    flutes(v, L3, 630, 960, p["snowsh"], 34, 0.85, 640, w=1.1)
    flutes(v, L3, 1020, 1290, p["flute"], 35, 0.7, 640, w=1.1)
    v.keyline(pts(L3), p["key"], 1.15, seed=2)
    # Nuptse's grey rock band: a broken strip that follows the wall a set depth below the crest
    nb = np.random.default_rng(37)
    bands = []
    x = 1060.0
    while x < 1620:
        w = nb.uniform(30, 90)
        d0 = 95 + 30 * math.sin(x / 90.0) + nb.uniform(-6, 6)
        y0 = float(np.interp(x, XS, L3)) + d0
        y1 = y0 + w * nb.uniform(0.05, 0.18)  # strata dip gently, not along the crest
        th = nb.uniform(5, 12)
        bands.append([(x, y0), (x + w, y1), (x + w - 4, y1 + th * 0.8), (x + 3, y0 + th)])
        x += w + nb.uniform(8, 40)
    v.fill(v.mask(bands) * m3, p["rock2"], alpha=0.0)  # disabled: thin bars read as sticks (kept for the next pass)
    # --- the sea of cloud filling the Khumbu valley ------------------------------------------------
    sea = v.mask([[(-40, SEA + 10), (1640, SEA + 10), (1640, 900), (-40, 900)]])
    # the valley under the cloud tops lies in shade: a darker gap between the tiers
    v.bokashi(sea, p["gap"], SEA + 10, p["cloudsh2"], 900, gamma=1.0)
    # c6 (lead review c5: rows of puffs lost in review): the sea's lit top is one calm flat band, with
    # long thin carved streaks; then only TWO Yoshida cloud masses at different depths, off-centre.
    v.bokashi(v.mask([[(-40, SEA + 10), (1640, SEA + 10), (1640, SEA + 34), (-40, SEA + 34)]]), p["cloudsh"], SEA + 10,
              p["gap"], SEA + 34)
    # c9 (lead review c8: the flat sea read as a lake with white cloud stickers lying on it): the streaks
    # and the two flat banks are gone; the sea is now built of overlapping cloud tiers, each with a
    # billowed lit top (cosine lobes >= 30 px) shading down into the next tier, so it reads as a cloud sea.
    tr = np.random.default_rng(433)
    # c18 (lead goals c18: stacked horizontal stripes, ruled darker bands between rows of scallops): THREE tiers
    # at uneven depths, each shaded by depth below its OWN billowed top (not by frame row), so every trough
    # follows the billows above it and no straight band crosses the sea; trough depth varies along each tier.
    for k, (ytop, amp, lo, hi) in enumerate([(SEA + 4, 16, 60, 170), (SEA + 74, 22, 80, 220),
                                              (SEA + 170, 26, 110, 290)]):
        xs = np.arange(v.fx0 - 60, v.fx0 + fw + 61, 4.0)
        ph, per = tr.uniform(0, 6.28), tr.uniform(260, 420)
        swell = (8 + 6 * k) * np.sin(xs / per + ph) + (4 + 2 * k) * np.sin(xs / (per * 0.37) + 2 * ph)
        base_y = ytop + swell
        ys = base_y.copy()
        x = v.fx0 - 60 - tr.uniform(0, 80)
        while x < v.fx0 + fw + 60:
            cls = tr.choice(3, p=[0.4, 0.42, 0.18])
            w = [tr.uniform(lo * 0.45, lo), tr.uniform(lo, hi), tr.uniform(hi, hi * 1.5)][cls]
            hgt = min(amp * 2.4, w * tr.uniform(0.13, 0.24)) * (1.0 if k else 0.75)
            u = (xs - x) / w
            ys = np.where((u > 0) & (u < 1), np.minimum(ys, base_y - hgt * np.sin(np.pi * np.clip(u, 0, 1)) ** 0.8), ys)
            x += w * tr.uniform(0.45, 0.85)
        top = list(zip(xs, ys))
        mt = v.mask([top + [(xs[-1], 905), (xs[0], 905)]])
        # depth of the shade below the billow tops swells slowly along the tier (deep troughs here, shallow there);
        # depths are taken below a smoothed envelope of the tops (~90 px), so the shade rolls with the billows
        # without tracing every scallop as a rim
        dvar = 1.0 + 0.35 * np.sin(xs / tr.uniform(150, 230) + tr.uniform(0, 6.28))
        kern = np.ones(23) / 23.0
        env = np.convolve(np.pad(ys, 11, mode="edge"), kern, mode="valid")
        lit = wb.mix(p["cloud"], p["cloudsh"], 0.3 - 0.06 * k)  # lit tops a step under the peak's snow (focal)
        contour_wipe(v, mt, xs, env, [(0.0, lit), (4 + 2 * k, lit), ((30 + 8 * k), p["cloudsh"]),
                                      ((80 + 20 * k), wb.mix(p["cloudsh"], p["cloudsh2"], 0.7))], dvar)
        v.keyline(top, p["cloudsh2"], 0.9, seed=440 + k, alpha=0.45)
    # --- the Kala Patthar crest: broken dark blocks, the cairn and prayer flags -----------------------
    # a dark rock spur at the right corner too (the moraine ridge), so the cloud sea sits in a frame
    sp = [(v.fx0 + fw + 30, 905), (v.fx0 + fw + 30, 742)]
    srng = np.random.default_rng(81)
    x = v.fx0 + fw + 30
    while x > v.fx0 + fw * 0.8:
        t = (v.fx0 + fw + 30 - x) / (fw * 0.2 + 30)
        sp.append((x, 742 + 150 * t ** 1.4 + srng.uniform(-5, 5)))
        x -= srng.uniform(14, 30)
    sp.append((v.fx0 + fw * 0.8 - 30, 905))
    msp = v.mask([sp])
    v.bokashi(msp, p["crest2"], 742, p["crest"], 900)
    v.keyline(sp[1:-1], p["crestkey"], 1.5, seed=82)
    cr = np.random.default_rng(71)
    cx0 = v.fx0 - 20
    crest = [(cx0, 900)]
    x = cx0
    while x < v.fx0 + fw * 0.72:
        t = (x - cx0) / (fw * 0.72)
        y = 716 + 170 * t ** 1.5 + cr.uniform(-6, 6)
        crest.append((x, y))
        x += cr.uniform(14, 34)
    crest += [(v.fx0 + fw * 0.72 + 40, 905), (cx0, 905)]
    mc = v.mask([crest])
    v.bokashi(mc, p["crest2"], 760, p["crest"], 900)
    # block facets: lit tops of a few broken boulders, carved lines between them
    facets = []
    for k in range(14):
        bx = cx0 + cr.uniform(0, fw * 0.55)
        by = float(np.interp(bx, [q[0] for q in crest[:-2]], [q[1] for q in crest[:-2]])) + cr.uniform(6, 60)
        s = cr.uniform(10, 26)
        facets.append([(bx, by), (bx + s, by - s * 0.3), (bx + s * 1.6, by + s * 0.1), (bx + s * 0.6, by + s * 0.35)])
    v.fill(v.mask(facets) * mc, p["crest2"], alpha=0.9)
    # c18c: a lit rim wipe along the crest line was tried and dropped (it read as a halo with stepped ends);
    # c18d: a valley-haze fade toward the crest's far end was marginal (not clearly better), also dropped
    v.keyline(crest[1:-2], p["crestkey"], 1.6, seed=72)
    # the cairn on the high point, at one scale with the flags (blocks ~1 m)
    kx, ky = v.fx0 + fw * 0.09, 726.0
    cairn = [(kx - 26, ky + 4), (kx - 20, ky - 22), (kx - 9, ky - 40), (kx + 6, ky - 44), (kx + 18, ky - 26), (kx + 26, ky + 6)]
    v.fill(v.mask([cairn]), p["crest"])
    v.fill(v.mask([[(kx - 18, ky - 22), (kx - 9, ky - 40), (kx + 4, ky - 42), (kx - 2, ky - 24)]]), p["crest2"])
    v.keyline(cairn, p["crestkey"], 1.2, seed=73)
    pole = (kx - 2, ky - 96)
    v.keyline([(kx - 2, ky - 40), pole], p["pole"], 1.6, seed=74)
    # c13 (audit c12: strings ended mid-slope): each lower string ends at a stake set in a small stone pile
    # standing on the crest surface
    cxs, cys = [q[0] for q in crest[1:-2]], [q[1] for q in crest[1:-2]]
    ends = []
    for ex in (v.fx0 + fw * 0.22, v.fx0 + fw * 0.34, v.fx0 + fw * 0.025):  # c14: the left string ends at a stake too
        gy = float(np.interp(ex, cxs, cys))
        ends.append((ex, gy - 30))
        st = [(ex - 11, gy + 6), (ex - 8, gy - 4), (ex - 2, gy - 9), (ex + 5, gy - 7), (ex + 11, gy + 6)]
        v.fill(v.mask([st]), p["crest"])
        v.fill(v.mask([[(ex - 7, gy - 3), (ex - 2, gy - 8), (ex + 3, gy - 6), (ex - 1, gy - 2)]]), p["crest2"])
        v.keyline(st, p["crestkey"], 1.0, seed=int(ex))
        v.keyline([(ex, gy - 6), (ex, gy - 32)], p["pole"], 1.4, seed=int(ex) + 1)
    prayer_flags(v, p, [(pole[0], pole[1], ends[1][0], ends[1][1], 30), (pole[0], pole[1] + 10, ends[0][0], ends[0][1], 20),
                        (pole[0], pole[1] + 4, ends[2][0], ends[2][1], 7)], 75)
    if mode == "night":
        # c13 (audit c12: a glow blob with no source): the light now comes from a small trekking tent
        # pitched on the crest, its canvas lit from inside
        tx = v.fx0 + fw * 0.28
        ty = float(np.interp(tx, cxs, cys)) + 4
        v.radial(v.ellipse_mask([(tx, ty - 10, 46, 26)]), "#ffc870", tx, ty - 10, 6, 46, alpha=0.22)
        tent = [(tx - 22, ty), (tx - 4, ty - 24), (tx + 2, ty - 25), (tx + 24, ty)]
        v.fill(v.mask([tent]), "#f0b45a")
        v.fill(v.mask([[(tx - 1, ty - 24), (tx + 2, ty - 25), (tx + 24, ty), (tx + 8, ty)]]), "#c98638")
        v.fill(v.mask([[(tx - 6, ty), (tx - 1, ty - 13), (tx + 3, ty)]]), "#fff0c4")
        v.keyline(tent, p["crestkey"], 1.1, seed=77)
    v.paper(0.010 if mode != "night" else 0.007)


def main():
    out = os.environ.get("WB_OUT", wb.NIGHT)
    t0 = time.time()
    fw = 1405.0
    for mode, name in [("noon", "everest-h12.00-app.png"), ("night", "everest-h21.00-app.png")]:
        v = wb.View(1280, 820, 0.0, 0.0, fw, ss=3, seed=7)
        draw(v, mode)
        print(v.save(os.path.join(out, name)), round(time.time() - t0, 1))
    v = wb.wall_view(SX - 0.5 * 1200, 100, 1200, ss=2)
    draw(v, "dusk")
    print(v.save(os.path.join(out, "wallpaper", "everest.png")), round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
