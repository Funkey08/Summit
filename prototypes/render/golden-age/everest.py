"""Mount Everest from Kala Patthar, as a golden-age travel poster.

Run: nice uv run --with numpy --with pillow --with skia-python python everest.py
"""
import math
import random
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
import galib  # noqa: E402  (c2: motion marks + stepped halos)
from s3marks import mopen, mclose  # noqa: E402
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
        # G-s1 c4: designed night (balance-c3 sev 3: snow nearly as bright as noon read as a blue day): the
        # hero's moonlit snow is the brightest land value, Nuptse's wall one step down, shade faces hard
        far="#bcc4ee", far_shade="#3e4684", far_rock="#2c3270",
        pyr="#3a4078", pyr_shade="#1c2050", band="#6a6488", band_shade="#3a365e", plume="#8a92c8",
        near="#7e86bc", near_shade="#30366e", near_rock="#22265a",
        sea="#3a3e7a", sea_under="#242862", crest="#0d0d24", crest2="#08081a", crest_lit="#1c1c3c",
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
        moon = (1052, 89)  # eve c4: app (1010, 85); the halo at app 662 still reached the title sky
        with galib.mark(s, "stars", "stars"):
            stars(s, random.Random(14), 300, 520, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70)
        galib.glow(s, *moon, 112, "#c9c3ef", 0.3, steps=3)  # c2: stepped crisp rings, no soft glow
        galib.moon(s, {"moon": "#fbf3d6"}, *moon, r=34, phase=0.2, tilt=-30)  # G-s1 c5: a thin crescent over the Khumbu (set stamp)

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
        sr.random()  # eve c4: no ledge is broken in two any more (broken pieces read as scattered dashes)
        segs = [(0.0, 1.0)]
        if fl <= 0.22:  # eve c4: the shortest ledges read as stray strokes; dropped (draws above kept)
            for _ in range(2 * 10):
                sr.uniform(-1, 1)
            continue
        wd *= 1.35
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
    # c17 (audit: the gradient wedge read as a soft blurred grey smudge): the plume is now flat poster colour with
    # crisp edges, two tones (a longer outer streamer mixed toward the sky, a shorter bright core), each tapering
    # to a point downwind; no opacity ramps
    def mix(a, b, t):
        a, b = a.lstrip("#"), b.lstrip("#")
        return "#" + "".join(f"{round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t):02x}" for i in (0, 2, 4))
    pr = random.Random(12)
    for (ln, wd, drop, tone, sd) in [(220, 34, 24, 0.45, 121), (130, 20, 12, 0.0, 122)]:
        g = random.Random(sd)
        top, bot = [], []
        n = 16
        for j in range(n + 1):
            t = j / n
            x = sx - 2 + ln * t
            yc = sy + 3 + drop * t ** 1.2
            w = (3 + wd * t ** 0.8) * (1 - 0.85 * t ** 3)
            top.append((x, yc - w * 0.45 - (1.5 + 4 * t) * abs(math.sin(t * 9.0 + sd)) + g.uniform(-0.5, 0.5)))
            bot.append((x, yc + w * 0.55))
        bot[0] = (sx + 10, sy + 16)
        tip = (sx - 2 + ln * 1.08, sy + 3 + drop * 1.1)
        s.p(smooth_path(top + [tip] + bot[::-1]), mix(c["plume"], c["sky"][1][1], tone))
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
    def nup(x, y, base_=base + 40, k=0.84, kl=0.92):
        # eve c2 (Nuptse/West Shoulder larger than the pyramid at thumbnail size): the left part is pressed too (kl)
        t = min(1.0, max(0.0, (x - 950) / 200.0))
        t = t * t * (3 - 2 * t)
        return base_ - (base_ - y) * (kl + (k - kl) * t)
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
            # eve c4 (shared: Nuptse's flutes read as spiky fingers): fewer, broader, shorter flutes, no forks
            ln = rr.uniform(70, 280) * scale * (0.6 if rr.random() < 0.35 else 1.0) * 0.5
            w = rr.uniform(6, 15) * scale * 1.9
            flute(x, y, ln, w, lean, c["near_shade"], rr)
            rr.random()  # (the old fork draw, kept so later draws stay put)
            x += rr.uniform(14, 40) / scale * 2.4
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
        with galib.mark(s, f"cloud-sea-{sd}", "clouds"):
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
    ctrl = [(-10, 800), (300, 784), (620, 768), (900, 748), (1120, 706), (1250, 684), (1380, 690), (1610, 744)]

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
    rows = []  # eve c1: the chorten below replaces the stacked-stone cairn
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
    s.add(f'<path d="M{cx},{cy - 66} L{cx},{cy - 140}" stroke="{c["string"]}" stroke-width="4"/>') if rows else None

    # eve c1 (culture at a glance): a whitewashed Sherpa chorten on the block pile replaces the stone cairn, the
    # prayer-flag strings tied to its gilt spire; two yaks with a red saddle cloth stand on the crest against
    # the cloud sea (bigger than true: they give life, as on the posters).
    ch = dict(noon=("#f8efd6", "#8d93b6", "#d6a640", "#9c7428", "#b8452e"),
              night=("#8a92c8", "#4a5090", "#6e6a7c", "#46425c", "#3c2a4a"),
              dusk=("#ffe2cc", "#b89cbc", "#f0b850", "#a8743a", "#b8452e"))
    mode_key = [k for k in PAL if PAL[k] is c][0]
    wh, wsh, gold, gold2, red = ch[mode_key]
    by0 = cy - 4
    sh_ = -1 if c["light"] == "right" else 1  # shade on the side away from the light
    # two-step plinth
    for (hw, y0, y1) in [(40, by0 - 18, by0), (31, by0 - 34, by0 - 18)]:
        s.rect(cx - hw, y0, 2 * hw, y1 - y0, wh)
        s.rect(cx + (0 if sh_ > 0 else -hw), y0, hw, y1 - y0, wsh)
    # the bell-shaped dome (bumpa)
    dy0 = by0 - 34
    s.p(f"M{cx - 27},{dy0} C{cx - 29},{dy0 - 22} {cx - 18},{dy0 - 36} {cx},{dy0 - 37} "
        f"C{cx + 18},{dy0 - 36} {cx + 29},{dy0 - 22} {cx + 27},{dy0} Z", wh)
    s.p(f"M{cx},{dy0} L{cx},{dy0 - 37} C{cx + sh_ * 18},{dy0 - 36} {cx + sh_ * 29},{dy0 - 22} {cx + sh_ * 27},{dy0} Z", wsh)
    # harmika box and the tapered gilt spire of rings with its parasol
    hy = dy0 - 37
    s.rect(cx - 9, hy - 12, 18, 12, wh)
    s.rect(cx + (0 if sh_ > 0 else -9), hy - 12, 9, 12, wsh)
    s.rect(cx - 10, hy - 14, 20, 3, red)
    # the painted Buddha eyes on the harmika, facing the viewer
    for ex in (-4.5, 4.5):
        s.p(f"M{cx + ex - 3},{hy - 6} Q{cx + ex},{hy - 9} {cx + ex + 3},{hy - 6} Q{cx + ex},{hy - 7.4} {cx + ex - 3},{hy - 6} Z",
            "#2a2440" if mode_key != "night" else "#1a1c40")
    sy0, sy1 = hy - 14, cy - 140
    s.p(path([(cx - 7, sy0), (cx - 2.5, sy1 + 10), (cx + 2.5, sy1 + 10), (cx + 7, sy0)]), gold)
    s.p(path([(cx, sy0), (cx, sy1 + 10), (cx + sh_ * 2.5, sy1 + 10), (cx + sh_ * 7, sy0)]), gold2)
    for k in range(1, 7):
        yy = sy0 + (sy1 + 10 - sy0) * k / 7
        s.rect(cx - 7 + 4.5 * k / 7, yy - 0.8, 14 - 9 * k / 7, 1.6, gold2)
    s.p(f"M{cx - 9},{sy1 + 11} Q{cx},{sy1 + 2} {cx + 9},{sy1 + 11} Z", gold)
    s.p(path([(cx - 1.6, sy1 + 4), (cx, sy1 - 2), (cx + 1.6, sy1 + 4)]), gold)

    def yak(x, flip, seed, load):
        g = random.Random(seed)
        y = crest_y(x) - 6
        f = -1 if flip else 1
        body = c["crest2"]
        lit = c["crest_lit"]
        s.add(f'<g transform="translate({x},{y}) scale(1.45) translate({-x},{-y})">')
        pts_ = [(x - 30 * f, y - 30), (x - 18 * f, y - 40), (x + 4 * f, y - 42), (x + 14 * f, y - 50), (x + 24 * f, y - 44),
                (x + 30 * f, y - 34), (x + 38 * f, y - 36), (x + 46 * f, y - 30), (x + 44 * f, y - 20), (x + 34 * f, y - 22),
                (x + 30 * f, y - 16), (x + 26 * f, y - 10), (x + 24 * f, y), (x + 19 * f, y), (x + 18 * f, y - 9),
                (x + 12 * f, y - 12), (x + 4 * f, y - 10), (x - 10 * f, y - 11), (x - 16 * f, y - 8), (x - 18 * f, y),
                (x - 23 * f, y), (x - 24 * f, y - 10), (x - 30 * f, y - 14), (x - 34 * f, y - 22)]
        s.p(path(pts_), body)
        # lit back on the light side
        s.p(path([(x - 18 * f, y - 40), (x + 4 * f, y - 42), (x + 14 * f, y - 50), (x + 24 * f, y - 44), (x + 12 * f, y - 40),
                  (x - 14 * f, y - 36)]), lit)
        # horns (pale) and the tail
        s.add(f'<path d="M{x + 36 * f},{y - 35} q{3 * f},-9 {9 * f},-10 M{x + 41 * f},{y - 34} q{4 * f},-5 {8 * f},-3" '
              f'stroke="#e8e0cc" stroke-width="2" fill="none" stroke-linecap="round"/>' if c["light"] == "right" else
              f'<path d="M{x + 36 * f},{y - 35} q{3 * f},-9 {9 * f},-10 M{x + 41 * f},{y - 34} q{4 * f},-5 {8 * f},-3" '
              f'stroke="{lit}" stroke-width="2" fill="none" stroke-linecap="round"/>')
        s.p(path([(x - 32 * f, y - 26), (x - 40 * f, y - 14), (x - 36 * f, y - 12), (x - 30 * f, y - 22)]), body)
        if load:
            s.p(path([(x - 12 * f, y - 40), (x + 12 * f, y - 44), (x + 13 * f, y - 26), (x - 12 * f, y - 24)]), red)
            s.p(path([(x - 12 * f, y - 40), (x + 12 * f, y - 44), (x + 11 * f, y - 41), (x - 11 * f, y - 37)]), gold)
        s.add("</g>")
    # G-s1 c4: a trekkers' camp on the crest (Gorak Shep / Kala Patthar tents: orange and yellow domes by day,
    # glowing from inside at night) and a low stone lodge with a lit window: the night's people and lights.
    # inks reused from the scene's palette (flags, rock, plume), so the camp adds ~2 inks, not 10
    fl = c["flags"]
    tc = dict(noon=[(fl[4], c["band_shade"]), (fl[2], c["band_shade"]), (fl[4], c["band_shade"])],
              dusk=[(fl[4], c["band_shade"]), (fl[2], c["band_shade"]), (fl[4], c["band_shade"])],
              night=[("#f0a850", "#b86a30")] * 3)[mode_key]
    # lodge: dry-stone walls, a low blue tin roof, the window warm only at night
    lx, lw = 120, 92
    ly = crest_y(lx + lw / 2) + 8
    wall, wall_sh = (c["near_rock"], c["pyr"]) if mode != "night" else (c["near_rock"], c["pyr_shade"])
    roof, roof_sh = (fl[0], c["pyr_shade"]) if mode != "night" else (c["sea"], c["sea_under"])
    s.p(path([(lx, ly), (lx, ly - 34), (lx + lw, ly - 34), (lx + lw, ly)]), wall)
    s.p(path([(lx + lw * 0.62, ly), (lx + lw * 0.62, ly - 34), (lx + lw, ly - 34), (lx + lw, ly)]), wall_sh)
    s.p(path([(lx - 8, ly - 32), (lx + 10, ly - 50), (lx + lw - 6, ly - 50), (lx + lw + 8, ly - 32)]), roof)
    s.p(path([(lx + lw * 0.58, ly - 32), (lx + lw * 0.66, ly - 50), (lx + lw - 6, ly - 50), (lx + lw + 8, ly - 32)]), roof_sh)
    wc = "#ffcf6a" if mode == "night" else c["string"]
    for wx in (lx + 14, lx + 36):
        s.rect(wx, ly - 26, 12, 10, wc)
    s.rect(lx + 64, ly - 24, 12, 24, wc)
    with galib.mark(s, "lodge-smoke", "smoke"):
        sm = c["plume"] if mode != "night" else c["sea"]
        # one tapering wisp leaning downwind (circles read as bubbles)
        cxs, cys = lx + 22, ly - 52
        left_, right_ = [], []
        for k in range(7):
            t = k / 6
            xc = cxs + 30 * t ** 1.4 + 3 * math.sin(t * 5)
            yc = cys - 52 * t
            w = 4.5 + 3 * math.sin(math.pi * min(t * 1.3, 1)) - 3 * t
            left_.append((xc - w, yc))
            right_.append((xc + w, yc))
        s.p(smooth_path(left_ + right_[::-1]), sm)
    for k, (tx, tw) in enumerate([(262, 52), (330, 44), (392, 56)]):
        ty = crest_y(tx) + 6 + (k % 2) * 4
        lit_, sh2 = tc[k % 3]
        s.p(f"M{tx - tw / 2},{ty} Q{tx - tw / 2 + 2},{ty - tw * 0.62} {tx},{ty - tw * 0.64} "
            f"Q{tx + tw / 2 - 2},{ty - tw * 0.62} {tx + tw / 2},{ty} Z", lit_)
        sx_ = 1 if c["light"] == "right" else -1
        s.p(f"M{tx},{ty} L{tx},{ty - tw * 0.64} Q{tx - sx_ * (tw / 2 - 2)},{ty - tw * 0.62} {tx - sx_ * tw / 2},{ty} Z", sh2)
        door = "#ffcf6a" if mode == "night" else c["string"]
        s.p(path([(tx - 6, ty), (tx, ty - tw * 0.34), (tx + 6, ty)]), door)
    yak(640, False, 3, True)
    yak(770, False, 4, False)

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
            w, h = 13 + (k % 3) * 2, 17 + (k % 2) * 4
            sk = g.uniform(-3, 3)
            col = c["flags"][(2 * k + seed) % 5]  # G-s1 c4: own colour order (balance-c3: same line as Ama Dablam)
            s.p(path([(x - w / 2, y), (x + w / 2, y + 1), (x + w / 2 + sk, y + h), (x - w / 2 + sk, y + h - 1)]), col)
    for k_, a_ in enumerate([(860, 744, 40, 22, 1), (1600, 640, 30, 14, 2), (1040, 716, 22, 10, 3)]):
        with galib.mark(s, f"prayer-flags-{k_}", "flags"):
            string(cx, cy - (138, 130, 120)[k_], *a_)
    if mode != "night":   # c2: a few alpine choughs riding the wind by the walls (marked: they glide in the app)
        galib.birds(s, {"bird": "#2a2a3e" if mode == "noon" else "#3a2a3a"},
                    [(1000, 198), (1030, 183), (1058, 206)], s=9, name="choughs")
    return s.text()


if __name__ == "__main__":
    t = render_all(build, "everest", "dusk", frame=(1.2, 0))  # eve c1: summit to ~57% of the width
    print("mean s", sum(t) / len(t))
