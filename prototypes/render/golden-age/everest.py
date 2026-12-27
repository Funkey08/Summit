"""Mount Everest from Kala Patthar, as a golden-age travel poster.

Run: nice uv run --with numpy --with pillow --with skia-python python everest.py
"""
import math
import random
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
from poster import (Svg, load_peak, ridge_pts, path, smooth_path, stars, render_all, cumulus, cloud_mass)

PEAK = load_peak("everest")
HZ = PEAK["projection"]["horizonY"]


def ymap(y):
    return 700 + (y - HZ) * 1.12


PAL = {
    "noon": dict(
        sky=[(0, "#0f2a78"), (0.55, "#2f5cae"), (1, "#8fb3dc")],
        far="#e9eef8", far_shade="#aab8dc", far_rock="#7d8aa8",
        pyr="#56576f", pyr_shade="#34344e", band="#c9b07a", band_shade="#8f7c5c", plume="#f4f6fb",
        near="#f7f8fb", near_shade="#b4c2e2", near_rock="#7a7f96",
        sea="#f4f2ec", sea_under="#c8cfe4", crest="#4a4038", crest2="#352d28", crest_lit="#6e5f50",
        flags=["#2f62c4", "#f4f2ea", "#d23a2a", "#3e9a50", "#f2c230"], string="#3a3030", light="right"),
    "night": dict(
        sky=[(0, "#060822"), (0.6, "#16184e"), (1, "#2f2f6e")],
        far="#a7b0e0", far_shade="#5c64a6", far_rock="#3c4280",
        pyr="#4a5088", pyr_shade="#262a5c", band="#7a7498", band_shade="#46426e", plume="#9aa2d8",
        near="#c4cbf0", near_shade="#5a62a4", near_rock="#30356e",
        sea="#4a4f92", sea_under="#2e3270", crest="#0d0d24", crest2="#08081a", crest_lit="#1c1c3c",
        flags=["#24306a", "#5a5e94", "#4a2a50", "#244a50", "#5a5230"], string="#05050f", light="left"),
    "dusk": dict(
        sky=[(0, "#26307a"), (0.5, "#6c5aa0"), (0.85, "#e09a8c"), (1, "#f2be8c")],
        far="#ffd2b0", far_shade="#9c8cc0", far_rock="#8a6a8a",
        pyr="#8a4a48", pyr_shade="#5a3448", band="#f2b878", band_shade="#b07a5c", plume="#ffe0c8",
        near="#ffc8a8", near_shade="#8f80bc", near_rock="#7a5a7a",
        sea="#e8b8b0", sea_under="#9a86b8", crest="#2a2236", crest2="#1c1828", crest_lit="#4a3a48",
        flags=["#3a5ab0", "#f2e6d8", "#c8402e", "#3e8a58", "#f0b83a"], string="#1c1420", light="left"),
}


def facets(s, pts, base, col, light, lean=0.28):
    """Shade one side of every crest: from each local peak a fall line runs down to the base; the side away
    from the light gets the shadow colour. Big clean facets, as on the posters."""
    n = len(pts)
    for i in range(1, n - 1):
        x, y = pts[i]
        if y < pts[i - 1][1] and y < pts[i + 1][1]:
            # walk to the neighbouring low point on the shadow side
            step = -1 if light == "right" else 1
            j = i
            while 0 < j < n - 1 and pts[j + step][1] > pts[j][1]:
                j += step
            seg = pts[min(i, j): max(i, j) + 1]
            fx = x + (base - y) * lean * (1 if light == "right" else -1)
            lx = pts[j][0] + (base - pts[j][1]) * lean * (1 if light == "right" else -1)
            poly = seg + [(fx, base), (lx, base)] if step == 1 else seg + [(fx, base), (lx, base)]
            s.p(path(poly), col)


def build(mode, W, H):
    c = PAL[mode]
    s = Svg(W, H)
    s.rect(0, 0, W, H, s.vgrad(c["sky"], 0, 640))
    if mode == "night":
        moon = (250, 130)
        stars(s, random.Random(14), 300, 520, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70)
        s.circle(*moon, 120, s.rgrad([(0, "#c9c3ef", 0.35), (1, "#c9c3ef", 0)], *moon, 120))
        s.circle(*moon, 42, "#fbf3d6")

    base = 760
    # ---- far range (layer 2): Changtse, Lho La, Everest's black summit pyramid
    far = ridge_pts(PEAK["layers"][2]["ridge"], ymap, tol=3.0)
    fd = path(far + [(1600, base), (0, base)])
    fc = s.clip(fd)
    s.add(f'<g clip-path="url(#{fc})">')
    s.p(fd, c["far"])
    facets(s, far, base, c["far_shade"], c["light"])
    sx, sy = min(far, key=lambda p: p[1])
    # the black pyramid: dark rock with snow only on its ledges, and the Yellow Band
    # left edge (SW face against the West Shoulder snow) broken into short uneven steps, not one ruled line
    er = random.Random(31)
    ledge = [(sx - 2, sy - 4)]
    for k in range(1, 9):
        t = k / 9
        ledge.append((sx - 230 * t + er.uniform(-6, 6), sy + 330 * t + er.uniform(-4, 4)))
    pyr = path(ledge + [(sx - 230, sy + 330), (sx - 120, sy + 300), (sx - 40, sy + 330), (sx + 60, sy + 290), (sx + 170, sy + 330), (sx + 260, sy + 330), (sx + 4, sy - 4)])
    s.p(pyr, c["pyr"])
    pc = s.clip(pyr)
    s.add(f'<g clip-path="url(#{pc})">')
    shade_poly = ([(sx + 2, sy - 4), (sx + 110, sy + 340), (sx + 300, sy + 340), (sx + 300, sy - 4)] if c["light"] == "left" else
                  [(sx + 2, sy - 4), (sx - 14, sy + 60), (sx - 34, sy + 150), (sx - 60, sy + 340), (sx - 300, sy + 340), (sx - 300, sy - 4)])
    # the Yellow Band: a tilted stratum (rising to the right, ref-2/ref-3) of uneven thickness with ragged edges
    br = random.Random(5)
    top, bot = [], []
    for k in range(15):
        x = sx - 150 + k * 22
        yc = sy + 92 - (x - sx) * 0.22 + 3 * math.sin(k * 1.3)
        th = 6 + 6 * math.sin(k * 0.7 + 1.0) ** 2 + br.uniform(-1.5, 1.5)
        top.append((x, yc - th * 0.5 + br.uniform(-1.5, 1.5)))
        bot.append((x, yc + th * 0.5 + br.uniform(-1.5, 1.5)))
    band_d = path(top + bot[::-1])
    # snow on the pyramid: streaks lying along the strata (same tilt as the band), tapering, of uneven
    # length, a few broken in two; plus a couple of gullies down the fall line from the summit ridge
    sr = random.Random(2)
    snow = []
    # (y below summit, start fraction across the face, length fraction, width): uneven gaps, both sides
    for (dyk, f0, fl, wd) in [(30, 0.30, 0.45, 4.0), (52, 0.05, 0.30, 3.5), (61, 0.55, 0.35, 5.0),
                              (118, 0.62, 0.30, 4.5), (132, -0.02, 0.38, 6.0), (150, 0.40, 0.22, 3.5),
                              (196, 0.12, 0.30, 5.5), (205, 0.70, 0.22, 4.0), (232, 0.30, 0.42, 6.5),
                              (268, -0.02, 0.26, 5.0), (281, 0.52, 0.30, 4.0)]:
        lo_x, hi_x = sx - dyk * 0.62, sx + dyk * 0.8
        ln = fl * (hi_x - lo_x)
        x0 = lo_x + f0 * (hi_x - lo_x)
        y0 = sy + dyk + (x0 - sx) * 0.22 * 0.5
        ph = sr.uniform(0, 6)
        segs = [(0.0, 1.0)] if sr.random() < 0.6 else [(0.0, 0.45), (0.6, 1.0)]
        for a, b in segs:
            m = 9
            up, dn = [], []
            for j in range(m + 1):
                t = a + (b - a) * j / m
                u = (t - a) / (b - a)
                x = x0 + ln * t
                y = y0 - (x - x0) * 0.22 + 0.9 * math.sin(t * 5 + ph)
                ww = wd * math.sin(math.pi * min(1.0, 0.08 + u * 0.92)) ** 0.6 + 0.6
                up.append((x, y - ww * 0.35 + sr.uniform(-0.6, 0.6)))
                dn.append((x, y + ww * 0.65 + sr.uniform(-1.2, 1.2)))
            snow.append(path(up + dn[::-1]))
    # c14: snow tongues where the rock meets the snowfields (ref-1: the pyramid is joined to the ridges by
    # snow-streaked faces, never a clean cut): tapering gullies rising from the lower edges into the rock, longer
    # and denser toward the foot, each leaning up the fall line toward the summit
    tg = random.Random(140)
    for k in range(26):
        u = tg.uniform(0.18, 1.0)              # depth below the summit (fraction of the 330 px face)
        yb_ = sy + 330 * u + 8
        side = tg.choice([-1, 1])
        # foot of the tongue on the face's edge, pulled a little inside
        ex = sx - 230 * u if side < 0 else sx + 260 * u
        bx_ = ex + (-side) * tg.uniform(14, 80) * u
        ln = tg.uniform(40, 120) * (0.4 + u)
        wd = tg.uniform(3, 8) * (0.5 + u)
        tx_ = bx_ + (sx - bx_) * ln / max(60.0, (yb_ - sy)) * 0.9
        ty_ = yb_ - ln
        mx, my = (bx_ + tx_) / 2 + tg.uniform(-4, 4), (yb_ + ty_) / 2
        snow.append(smooth_path([(bx_ - wd, yb_ + 6), (mx - wd * 0.45, my), (tx_, ty_), (mx + wd * 0.35, my + 3),
                                 (bx_ + wd, yb_ + 6)]))
    # snow skirt: the lowest part of the face is mostly snow with rock ribs, so the dark rock ends in a ragged hem
    hem = [(sx - 260, sy + 360)]
    for k in range(29):
        x = sx - 240 + k * 18
        dy_ = 205 + 22 * math.sin(k * 1.7) + tg.uniform(-14, 14) + (26 if k % 3 == 0 else 0) + max(0, x - sx) * 0.12
        hem.append((x, sy + dy_ + (x - sx) * 0.08))
    hem.append((sx + 300, sy + 360))
    snow.append(path(hem))
    # lit face: band + snow; shade face: drawn again in shade tones, clipped to the shade side
    s.p(band_d, c["band"])
    for d in snow:
        s.p(d, c["far"])
    shc = s.clip(path(shade_poly))
    s.add(f'<g clip-path="url(#{shc})">')
    s.p(path(shade_poly), c["pyr_shade"])
    s.p(band_d, c["band_shade"])
    for d in snow:
        s.p(d, c["far_shade"])
    s.add("</g>")
    s.add("</g>")
    s.add("</g>")
    # the summit plume: a torn, wind-blown streak streaming right (east) off the top, as in ref-1 — several
    # thin tapering strands that fan out and break into wisps, never one solid lens
    # c15: the long curling ribbons read as a sticker; ref-1 shows a SHORT wedge of blown snow leaving the summit on
    # the lee (east) side, widening downwind and fading out: one wedge (crisp top edge, frayed lower edge) whose
    # opacity falls along its length, a fainter wider layer behind, both seated on the summit ridge
    pr = random.Random(12)
    for (ln, wd, drop, op0, sd) in [(230, 46, 26, 0.55, 121), (170, 30, 14, 0.85, 122)]:
        g = random.Random(sd)
        gid = s.uid("pl")
        s.defs.append(f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="{sx}" y1="0" x2="{sx + ln * 0.92}" y2="0">'
                      f'<stop offset="0" stop-color="{c["plume"]}" stop-opacity="{op0}"/>'
                      f'<stop offset="0.45" stop-color="{c["plume"]}" stop-opacity="{op0 * 0.7:.2f}"/>'
                      f'<stop offset="1" stop-color="{c["plume"]}" stop-opacity="0"/></linearGradient>')
        top, bot = [], []
        n = 16
        for j in range(n + 1):
            t = j / n
            x = sx - 2 + ln * t
            yc = sy + 3 + drop * t ** 1.2
            w = 3 + wd * t ** 0.8
            # billowed top (rounded swells growing downwind), softly frayed underside
            top.append((x, yc - w * 0.4 - (2 + 7 * t) * abs(math.sin(t * 9.0 + sd)) + g.uniform(-0.8, 0.8)))
            bot.append((x, yc + w * 0.6 * (1.0 if j % 2 else g.uniform(0.8, 0.95)) + 6 * t))
        # the wedge's root hugs the lee ridge just below the summit
        bot[0] = (sx + 10, sy + 16)
        s.p(smooth_path(top + bot[::-1]), f"url(#{gid})")
    for k, (dy0, ln, wd, drop, op) in enumerate([]):
        x0, y0 = sx + 4, sy + dy0
        top, bot = [], []
        n = 9
        for j in range(n + 1):
            t = j / n
            x = x0 + ln * t
            y = y0 + drop * t ** 1.4 + 4 * math.sin(t * 7 + k)
            w = wd * math.sin(math.pi / 2 * min(1.0, t * 3 + 0.1)) ** 0.7 * (1 - 0.75 * t) + 0.8
            top.append((x, y - w * pr.uniform(0.6, 1.1)))
            bot.append((x, y + w * pr.uniform(0.3, 0.8)))
        s.p(smooth_path(top + bot[::-1]), c["plume"], f'fill-opacity="{op}"')
        # torn-off wisps beyond the strand's end
        for q in range(2):  # c13: torn-off wisps dropped (read as detached paper flecks); rng draws kept
            t0 = 1.05 + 0.18 * q + pr.uniform(0, 0.08)
            wl = pr.uniform(14, 30) * (1 - 0.3 * q)

    # ---- near range (layer 3): the West Shoulder and Nuptse's great fluted wall
    # c13: Nuptse pressed down about the valley floor (a poster liberty) so Everest's dark pyramid is the one
    # highest summit; blended in from x 950 to 1150 so the col keeps its shape
    def nup(x, y, base_=base + 40, k=0.84):
        t = min(1.0, max(0.0, (x - 950) / 200.0))
        t = t * t * (3 - 2 * t)
        return base_ - (base_ - y) * (1 - (1 - k) * t)
    near = [(x, nup(x, y)) for x, y in ridge_pts(PEAK["layers"][3]["ridge"], ymap, tol=3.0)]
    nd = path(near + [(1600, base + 40), (0, base + 40)])
    nc = s.clip(nd)
    s.add(f'<g clip-path="url(#{nc})">')
    s.p(nd, c["near"])
    facets(s, near, base + 40, c["near_shade"], c["light"], lean=0.22)
    # ice flutes and rock ribs on Nuptse (ref-1): many narrow fluted runnels hanging from the crest, unevenly
    # spaced, of different length, each tapering and gently curving down the fall line, a few forking; short
    # rock ribs show between them near the crest. Replaces the nine plain wedges.
    rr = random.Random(4)
    ridge3 = PEAK["layers"][3]["ridge"]

    def flute(x, y, ln, w, lean, col, g):
        n = 6
        left, right = [], []
        for k in range(n + 1):
            t = k / n
            ww = w * (1 - t) ** 0.9 + 0.6
            px = x + lean * ln * t + 3 * math.sin(t * 3.1 + x) * t
            py = y + ln * t
            left.append((px - ww * 0.5 + g.uniform(-0.6, 0.6), py))
            right.append((px + ww * 0.5, py + g.uniform(-1, 1)))
        s.p(path(left + right[::-1]), col)
    for (lo_i, hi_i, lean, scale) in [(222, 400, -0.1, 1.0), (82, 210, 0.08, 0.7)]:
        x = lo_i * 4.0
        while x < hi_i * 4.0:
            i = int(x / 4)
            y = nup(x, ymap(ridge3[i])) + rr.uniform(2, 10)
            ln = rr.uniform(70, 280) * scale * (0.6 if rr.random() < 0.35 else 1.0)
            w = rr.uniform(6, 15) * scale
            flute(x, y, ln, w, lean, c["near_shade"], rr)
            if rr.random() < 0.25:  # a fork part-way down
                flute(x + lean * ln * 0.4 + rr.choice([-1, 1]) * 4, y + ln * 0.4, ln * 0.45, w * 0.6, lean - 0.1, c["near_shade"], rr)
            x += rr.uniform(14, 40) / scale
    s.add("</g>")

    # ---- a sea of cloud filling the Khumbu valley (ref-4): a flat sheet whose top heaves into a few broad,
    # low swells of different size, each lit on top and shaded below
    sea_y = 700
    lt = 1 if c["light"] == "right" else -1
    def wavy(y0, amp, seed, step=16):
        g = random.Random(seed)
        ph = [g.uniform(0, 6.28) for _ in range(3)]
        return [(x, y0 + amp * (0.55 * math.sin(x / 37.0 + ph[0]) + 0.3 * math.sin(x / 13.0 + ph[1])
                                 + 0.35 * math.sin(x / 91.0 + ph[2])) + g.uniform(-1.2, 1.2))
                for x in range(-20, 1661, step)]
    s.p(path(wavy(sea_y - 6, 5, 61) + [(1660, H + 10), (-20, H + 10)]), c["sea"])
    for (cx, w, h, sd) in [(140, 420, 34, 41), (520, 360, 26, 42), (930, 520, 40, 43), (1420, 460, 30, 44)]:
        cloud_mass(s, cx, sea_y - 4, w, h, sd, c["sea"], c["sea_under"], light=lt, aspect=1.5)
    s.p(path(wavy(sea_y - 13, 4, 62) + [(1660, H + 10), (-20, H + 10)]), c["sea"])
    # lower cloud tops in shadow: broken lobes of different widths, never one ruled line
    lob = random.Random(63)
    pts_ = [(-20, sea_y + 34)]
    x = -20.0
    while x < 1660:
        wl = lob.uniform(40, 150)
        hl = lob.uniform(4, 13)
        for k in range(1, 7):
            t = k / 6
            pts_.append((x + wl * t, sea_y + 34 + lob.uniform(-2, 4) * 0 - hl * math.sin(math.pi * t) ** 0.8))
        x += wl
    s.p(smooth_path(pts_ + [(1660, H + 10), (-20, H + 10)]), c["sea_under"])

    # ---- Kala Patthar's crest: a ridge of angular gneiss boulders (ref-5, ref-6), diagonal up to the right,
    # each boulder an irregular polygon with one lit facet toward the light, smaller rubble lower down
    cr = random.Random(9)
    ctrl = [(-10, 905), (300, 852), (620, 792), (900, 748), (1120, 706), (1250, 684), (1380, 690), (1610, 744)]

    def crest_y(x):
        for (xa, ya), (xb, yb) in zip(ctrl, ctrl[1:]):
            if xa <= x <= xb:
                return ya + (yb - ya) * (x - xa) / (xb - xa)
        return ctrl[-1][1]
    crest_pts = []
    x = -10.0
    while x < 1610:
        crest_pts.append((x, crest_y(x) + cr.uniform(-9, 9)))
        x += cr.uniform(22, 70)
    crest_pts.append((1610, crest_y(1610)))
    ground = path(crest_pts + [(1610, H + 10), (-10, H + 10)])
    s.p(ground, c["crest"])
    cc = s.clip(ground)
    s.add(f'<g clip-path="url(#{cc})">')
    lo = random.Random(19)
    lower = []
    x = -10.0
    while x < 1620:
        lower.append((x, 990 - (x + 10) * 0.103 + lo.uniform(-14, 14)))
        x += lo.uniform(40, 110)
    lower.append((1610, 826))
    s.p(path(lower + [(1610, H + 10), (-10, H + 10)]), c["crest2"])
    s.add("</g>")
    lsign = 1 if c["light"] == "right" else -1

    def boulder(bx, by, r, g):
        n = g.randint(5, 7)
        pts_ = []
        for k in range(n):
            a = math.pi + math.pi * k / (n - 1) + g.uniform(-0.15, 0.15)
            rr_ = r * g.uniform(0.7, 1.15)
            pts_.append((bx + rr_ * math.cos(a) * 1.3, by + rr_ * math.sin(a) * g.uniform(0.6, 0.95)))
        pts_ = [(bx - r * 1.25, by + 2)] + pts_ + [(bx + r * 1.25, by + 2)]
        d = path(pts_)
        s.p(d, c["crest2"])
        # three values per block: the light-side face (split by a break line from the top vertex), the top,
        # and the shadow side
        top_i = min(range(len(pts_)), key=lambda i: pts_[i][1])
        tx, ty = pts_[top_i]
        bxk = bx - lsign * r * g.uniform(0.1, 0.4)
        bc = s.clip(d)
        s.add(f'<g clip-path="url(#{bc})">')
        s.p(path([(tx, ty - 2), (bxk, by + 4), (bx + lsign * r * 3, by + 4), (bx + lsign * r * 3, ty - 2)]), c["crest"])
        s.p(path([(tx, ty - 2), (tx - lsign * r * 0.2, ty + r * 0.35), (bx + lsign * r * 3, ty + r * 0.25 + g.uniform(0, r * 0.2)),
                  (bx + lsign * r * 3, ty - 2)]), c["crest_lit"])
        s.add("</g>")
    for k in range(16):
        bx = -40 + k * 108 + cr.uniform(-30, 30)
        if 1210 < bx < 1290:
            continue
        r = cr.uniform(26, 58) * (0.8 + 0.4 * (1 - bx / 1600))
        by_ = crest_y(bx) + cr.uniform(4, 14)
        if bx - r * 1.5 < 0 and bx + r * 1.5 < 60:
            continue  # would leave only a sliver at the left frame edge
        boulder(bx, by_, r, cr)
    for k in range(9):  # a few big blocks on the slope below the crest (no confetti)
        bx = -20 + k * 190 + cr.uniform(-40, 40)
        by = crest_y(bx) + cr.uniform(70, 160)
        if by > H - 10:
            continue
        boulder(bx, by, cr.uniform(18, 34), cr)
    # cairn: seated on a low pile of blocks that merges into the crest (never on the cloud behind)
    cx, cy = 1250, 692
    s.p(path([(cx - 92, cy + 26), (cx - 70, cy + 2), (cx - 40, cy - 6), (cx + 36, cy - 8), (cx + 66, cy + 0), (cx + 96, cy + 26)]), c["crest"])
    s.p(path([(cx - 40, cy - 6), (cx + 36, cy - 8), (cx + 66, cy + 0), (cx + 20, cy + 2)]), c["crest_lit"])
    # c13: built from irregular stacked stones (the four even trapezoids read as a wedding cake)
    cg = random.Random(77)
    rows = [(-36, 36, 0, 3), (-28, 28, -17, 3), (-22, 20, -33, 2), (-15, 14, -48, 2), (-10, 8, -61, 1)]
    for (xa, xb, dy, nst) in rows:
        cuts = sorted([xa] + [cg.uniform(xa + 8, xb - 8) for _ in range(nst - 1)] + [xb])
        for a_, b_ in zip(cuts, cuts[1:]):
            hh = cg.uniform(13, 18)
            yb_ = cy + dy + cg.uniform(-1, 1.5)
            st = [(cx + a_ + 1, yb_), (cx + a_ - 1, yb_ - hh * 0.45), (cx + a_ + 3, yb_ - hh * cg.uniform(0.85, 1.0)),
                  (cx + (a_ + b_) / 2, yb_ - hh * cg.uniform(0.95, 1.1)), (cx + b_ - 2, yb_ - hh * cg.uniform(0.8, 0.95)),
                  (cx + b_ + 1, yb_ - hh * 0.4), (cx + b_ - 1, yb_)]
            s.p(path(st), c["crest2"])
            lit = [st[2], st[3], st[4], ((st[4][0] + st[5][0]) / 2, (st[4][1] + st[5][1]) / 2 + 2),
                   (cx + (a_ + b_) / 2 + 3, yb_ - hh * 0.5), ((st[1][0] + st[2][0]) / 2 + 1, (st[1][1] + st[2][1]) / 2)]
            s.p(path(lit), c["crest_lit"])
    s.add(f'<path d="M{cx},{cy - 66} L{cx},{cy - 140}" stroke="{c["string"]}" stroke-width="4"/>')

    # prayer-flag strings: catenaries from the pole down to rocks, small flat flags in the five colours
    def string(x0, y0, x1, y1, sag, nflags, seed):
        g = random.Random(seed)
        pts_ = []
        for k in range(nflags + 1):
            t = k / nflags
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t + sag * 4 * t * (1 - t)
            pts_.append((x, y))
        s.add(f'<path d="{smooth_path(pts_, close=False)}" stroke="{c["string"]}" stroke-width="1.6" fill="none"/>')
        for k in range(1, nflags):
            x, y = pts_[k]
            w, h = 15, 19
            sk = g.uniform(-3, 3)
            col = c["flags"][k % 5]
            s.p(path([(x - w / 2, y), (x + w / 2, y + 1), (x + w / 2 + sk, y + h), (x - w / 2 + sk, y + h - 1)]), col)
    string(cx, cy - 138, 860, 744, 40, 22, 1)
    string(cx, cy - 130, 1600, 640, 30, 14, 2)
    string(cx, cy - 120, 1040, 716, 22, 10, 3)
    return s.text()


if __name__ == "__main__":
    t = render_all(build, "everest", "dusk")
    print("mean s", sum(t) / len(t))
