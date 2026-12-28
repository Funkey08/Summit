"""Mt. Fuji from the north shore of Lake Kawaguchi, as a golden-age travel poster.

Run: nice uv run --with numpy --with pillow --with skia-python python fuji.py
"""
import math
import random
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
import galib  # noqa: E402  (c2: motion marks + stepped halos)
from s3marks import mopen, mclose  # noqa: E402
from poster import (Svg, load_peak, ridge_pts, path, smooth_path, blob, mirror, stars, render_all, cumulus, moon_path, cloud_mass)

PEAK = load_peak("fuji")
HZ = PEAK["projection"]["horizonY"]


def ymap(y):
    return 700 + (y - HZ) * 1.15


PAL = {
    "noon": dict(
        sky=[(0, "#2c5fa8"), (0.45, "#6fa3d3"), (0.8, "#cfe0e6"), (1, "#f4e8cc")],
        lit="#8a90c8", mid="#6a6fb0", shade="#4c5092", forest="#2e4466", forest2="#253a58",
        snow_lit="#fdfaf1", snow_mid="#e2e8f4", snow_shade="#b9c5e2", gully="#aebbdc",
        cloud="#fffbf2", cloud_under="#cdd2ea", shore="#2a4648", shore2="#3a5a52", wall="#cec2a4", roof="#8a3e30",
        win=None, lake=[(0, "#3c78b8"), (1, "#1e4f8c")], lake_tint="#1f4f8a", lake_a=0.48, streak="#9cc3e6",
        bank="#c9a35c", bank2="#a27c3e", bank3="#7f5a2a", grass="#dcc79a", plume="#f2ead6",
        leaf=["#c66a40", "#a84e32", "#d6904e", "#7a3826"], trunk="#3c2a22", light="left"),
    "night": dict(
        sky=[(0, "#090c2c"), (0.5, "#1c1f58"), (0.85, "#36367a"), (1, "#4b4588")],
        lit="#3f4388", mid="#2f3274", shade="#23255c", forest="#181b44", forest2="#13163a",
        snow_lit="#dfe5fa", snow_mid="#aeb8e2", snow_shade="#7c86c0", gully="#8992c8",
        cloud="#5c609e", cloud_under="#353874", shore="#0e1030", shore2="#14173a", wall="#2a2a55", roof="#0b0c26",
        win="#ffcf6a", lake=[(0, "#1a1f55"), (1, "#0b0e30")], lake_tint="#0b0e30", lake_a=0.5, streak="#f3e3ae",
        bank="#1c1a3e", bank2="#16143a", bank3="#100e2c", grass="#2c2a58", plume="#8f8cc0",
        leaf=["#2e2648", "#251e3e", "#3a2e54", "#1a1532"], trunk="#120a1c", light="left"),
    "dusk": dict(
        sky=[(0, "#2e3584"), (0.4, "#7a5d9e"), (0.72, "#e08f8f"), (1, "#f8c483")],
        lit="#9a6f9e", mid="#725e9c", shade="#4e4a88", forest="#33355f", forest2="#2a2c52",
        snow_lit="#ffd8c8", snow_mid="#f2bccb", snow_shade="#a6a6d8", gully="#c99fbe",
        cloud="#ffd9b8", cloud_under="#c58ba6", shore="#2b2a52", shore2="#3a3462", wall="#9a809a", roof="#2f2c58",
        win="#ffd27a", lake=[(0, "#7d6aa6"), (1, "#3b3d80")], lake_tint="#3a3c7e", lake_a=0.45, streak="#ffd6a8",
        bank="#a8654a", bank2="#7f4a3e", bank3="#5a3236", grass="#c48a62", plume="#f6d9b8",
        leaf=["#cc5e3c", "#aa4630", "#d8804a", "#6e2c26"], trunk="#2e1d22", light="right"),
}


def build(mode, W, H):
    c = PAL[mode]
    rng = random.Random(7)
    s = Svg(W, H)
    WATER = 708.0

    # ---- sky (smooth gradient, as on Broders' PLM skies)
    s.rect(0, 0, W, WATER + 2, s.vgrad(c["sky"], 0, WATER))
    if mode == "night":
        moon = (1141, 217)  # eve c4: app (1050, 110), right of the cone, out of the title sky
        with galib.mark(s, "stars", "stars"):
            stars(s, random.Random(11), 230, 560, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70)
        galib.glow(s, *moon, 112, "#c9c3ef", 0.3, steps=3)  # c2: stepped crisp rings, no soft glow
        s.circle(*moon, 46, "#fbf3d6")
    if mode == "dusk" and False:  # c14: the low band of flat sun-lit sky strips read as stickers; dropped
        for (x, y, w) in [(120, 520, 320), (980, 470, 260), (1180, 560, 380), (60, 600, 240)]:
            s.p(smooth_path([(x, y), (x + w * 0.3, y - 10), (x + w, y - 3), (x + w * 0.95, y + 7), (x + 10, y + 8)]),
                "#f6b48c", 'fill-opacity="0.85"')

    mark = s.mark()
    # ---- Fuji: the true ridge from the DEM, simplified into a few straight facets.
    # The whole cone is lifted 1.13x about the waterline: the upper slopes then sit at ~33-35 deg, as in the
    # Kawaguchi photos (references/fuji/ref-1, ref-3), instead of the broad low hill the raw frame gave.
    s.add(f'<g transform="translate(0,{WATER}) scale(1,1.13) translate(0,{-WATER})">')
    ridge = list(PEAK["layers"][2]["ridge"])
    # c13 (audit: a stepped plateau and notch on the right flank): smooth the east flank with a moving mean
    # and make it fall monotonically, so it reads as Fuji's continuous concave curve; the left flank is untouched
    i0 = min(range(len(ridge)), key=lambda i: ridge[i])
    raw = ridge[:]
    run_max = raw[i0]
    for i in range(i0 + 1, len(raw)):
        lo_, hi_ = max(i0, i - 14), min(len(raw), i + 15)
        v = sum(raw[lo_:hi_]) / (hi_ - lo_)
        w = min(1.0, (i - i0) / 12.0)
        v = raw[i] * (1 - w) + v * w
        run_max = max(run_max, v)
        ridge[i] = run_max
    pts = ridge_pts(ridge, ymap, tol=3.0)
    sy = min(y for _, y in pts)
    sx = 800.0
    cone = path(pts + [(1600, WATER + 6), (0, WATER + 6)])
    cid = s.clip(cone)
    s.add(f'<g clip-path="url(#{cid})">')
    s.p(cone, c["mid"])
    left_face = path([(sx - 30, sy - 5), (sx - 38, sy + 60), (sx - 72, sy + 130), (sx - 66, sy + 190),
                      (sx - 118, sy + 280), (sx - 150, sy + 360), (sx - 200, WATER + 10), (-10, WATER + 10), (-10, sy - 5)])
    # The shade boundary follows a real arete (the Yoshida-side ridge, ref-1): it bends and steps, then fades
    # into the forest skirt instead of running as a ruler line from the summit to the base.
    arete = [(sx + 25, sy - 5), (sx + 32, sy + 40), (sx + 22, sy + 95), (sx + 48, sy + 150), (sx + 40, sy + 205),
             (sx + 78, sy + 270), (sx + 70, sy + 320), (sx + 112, sy + 400), (sx + 150, WATER + 10)]
    right_face = path(arete + [(1610, WATER + 10), (1610, sy - 5)])
    s.p(left_face, c["lit"] if c["light"] == "left" else c["shade"])
    s.p(right_face, c["shade"] if c["light"] == "left" else c["lit"])
    # forest skirt: a dark band with a gently scalloped tree-line
    fl = [(x, 628 + 7 * math.sin(x / 37.0) + 5 * math.sin(x / 13.0 + 1)) for x in range(-20, 1640, 20)]
    s.p(path(fl + [(1620, WATER + 10), (-20, WATER + 10)]), c["forest"])
    fl2 = [(x, 668 + 5 * math.sin(x / 29.0 + 2)) for x in range(-20, 1640, 20)]
    s.p(path(fl2 + [(1620, WATER + 10), (-20, WATER + 10)]), c["forest2"])
    # snow cap with ragged fingers that follow the radial gullies
    # one snow line (same altitude), broken by long fingers down the radial gullies
    # Real Fuji snow line (refs 1-3): a few long tongues down the big gullies (Yoshida-Osawa etc.), broad short
    # lobes between them, and bare-rock notches where ribs cut up into the cap; irregular spacing, no comb.
    edge = []
    r2 = random.Random(4)
    x = 1180.0
    k = 0
    while x >= 420:
        base = 440 + 16 * math.sin(x / 95.0 + 1.0) + 6 * math.sin(x / 31.0 + 2)
        centre = max(0.2, 1 - abs(x - sx) / 520)
        edge.append((x, base))
        gap = r2.uniform(38, 105)
        kind = r2.random()
        fx = x - gap * r2.uniform(0.35, 0.65)
        if kind < 0.45:      # gully tongue, leaning with the slope
            # eve c4 (shared: Fuji caps read as spiky fingers/drips): broad blunt tongues, depth <= ~half the width
            fw = r2.uniform(8, 16) * 1.9
            depth = r2.uniform(45, 110) * centre
            # c18: a tongue reaching below y 500 mirrors as a lone pale stick poking up out of the lake just above
            # the near bank (its wider upper part is hidden by the bank); keep every tip above that line
            depth = min(depth * 0.6, fw * 1.05, 500 - base)
            lean = (fx - sx) * 0.15 * depth / 100
            edge += [(fx + fw, base + 2), (fx + fw * 0.6 + lean * 0.5, base + depth * 0.6),
                     (fx + fw * 0.3 + lean, base + depth), (fx - fw * 0.35 + lean, base + depth * 0.92),
                     (fx - fw * 0.7 + lean * 0.5, base + depth * 0.45), (fx - fw, base + 3)]
        elif kind < 0.88:    # broad short lobe of snow, lopsided
            fw = r2.uniform(14, 28)
            depth = r2.uniform(12, 30) * (0.5 + centre)
            edge += [(fx + fw, base + 1), (fx + fw * 0.25, base + depth), (fx - fw * 0.45, base + depth * 0.5),
                     (fx - fw, base + 2)]
        else:                # a rock rib notching up into the cap (eve c4: flat-shouldered, not a tooth)
            fw = r2.uniform(6, 12) * 1.6
            depth = r2.uniform(10, 20) * 0.8
            edge += [(fx + fw, base), (fx + fw * 0.35, base - depth), (fx - fw * 0.3, base - depth * 0.85), (fx - fw, base + 1)]
        x -= gap
        k += 1
    snow = path([(1200, -10)] + edge + [(400, -10)])
    # a few detached snow patches lower down the main gullies (not a row of streaks)
    # c18: the two detached patches lower down read as floating slivers/stray marks at app size: dropped
    streaks = ""
    for (gx, gy, ln, w_) in []:
        lean = (gx - sx) * 0.15 * ln / 100
        streaks += path([(gx - w_, gy), (gx + w_ * 0.6, gy + 2), (gx + lean + 0.8, gy + ln), (gx + lean - 0.8, gy + ln * 0.9)]) + " "
    snow_all = snow + " " + streaks
    s.p(snow_all, c["snow_mid"])
    sl = s.clip(left_face)
    sr = s.clip(right_face)
    s.add(f'<g clip-path="url(#{sl})"><path d="{snow_all}" fill="{c["snow_lit"] if c["light"] == "left" else c["snow_shade"]}"/></g>')
    s.add(f'<g clip-path="url(#{sr})"><path d="{snow_all}" fill="{c["snow_shade"] if c["light"] == "left" else c["snow_lit"]}"/></g>')
    # gully shadows: thin radial wedges from the crater rim
    snowclip = s.clip(snow)
    s.add(f'<g clip-path="url(#{snowclip})">')
    for i_, (ang, ln) in enumerate([(-0.62, 160), (-0.45, 120), (-0.25, 190), (0.05, 150), (0.22, 175), (0.4, 120), (0.58, 150)]):
        # c18: gullies start at different depths below the rim (not one ruled fan from a single ring)
        off = [0, 22, 6, 30, 12, 26, 4][i_]
        x0 = sx + (60 + off * 0.9) * math.sin(ang)
        y0 = sy + 8 + off
        ln = ln - off * 0.5
        x1, y1 = x0 + ln * math.sin(ang) * 1.3, y0 + ln
        # eve c2 (known fault: gully hairlines): broader couloir bands, widest a third of the way down, blunt foot
        w0 = [5, 4, 7, 5, 6, 4, 5][i_]
        xm, ym = x0 + (x1 - x0) * 0.35, y0 + (y1 - y0) * 0.35
        s.p(path([(x0 - w0 * 0.3, y0), (xm - w0 * 0.6, ym), (x1 - 1.5, y1), (x1 + 1.5, y1), (xm + w0 * 0.6, ym),
                  (x0 + w0 * 0.3, y0)]), c["gully"], 'fill-opacity="0.6"')
    s.add("</g>")
    s.add("</g>")
    s.add("</g>")

    # ---- flank clouds at 2,000-2,800 m: drifting stratocumulus, lobed on top, an uneven rounded underside
    # (Broders' clouds: one lit mass over one shadow mass whose lower edge bulges and tapers).
    def cloud(cx, cy, w, hgt, seed, tilt=0.0):
        g = random.Random(seed)
        nb = 6
        top = []
        for i in range(nb + 1):
            t = i / nb
            env = math.sin(math.pi * (0.08 + 0.84 * t)) ** 0.7
            hh = hgt * env * g.uniform(0.75, 1.15) * (1 - 0.35 * t)
            top.append((cx - w / 2 + t * w, cy - hh - tilt * (t - 0.5) * w))
        bot = []
        for i in range(nb, -1, -1):
            t = i / nb
            env = math.sin(math.pi * (0.05 + 0.9 * t)) ** 1.2
            bot.append((cx - w / 2 + t * w + g.uniform(-6, 6), cy + hgt * 0.32 * env * g.uniform(0.5, 1.2)))
        ends = [(cx + w / 2 + w * 0.06, cy + 2)]
        d = smooth_path(top + ends + bot + [(cx - w / 2 - w * 0.05, cy + 1)])
        s.p(d, c["cloud_under"])
        # lit upper mass: same top, its lower edge a wave sitting a third of the way down
        mid = []
        for i in range(nb * 2, -1, -1):
            t = i / (nb * 2)
            mid.append((cx - w / 2 + t * w, cy - hgt * 0.05 + 7 * math.sin(t * 9 + seed) * math.sin(math.pi * t)))
        s.p(smooth_path(top + mid), c["cloud"])
    lt = -1 if c["light"] == "left" else 1
    # Fuji's flank belt (~2,000 m, ref-2/ref-3): long, thin, flat stratus strips lying across the lower slopes
    # just above the forest, broken into pieces of different length; no puffs pasted on the cone.
    def strip(x0, x1, y, h, seed):
        # c12: the strips were thin flat lines; now a low bank with a few soft swells on top (one taller than the
        # rest, ends tapering into the slope) and a nearly level, slightly bulging underside
        g = random.Random(seed)
        n = 16
        ph = g.uniform(0, 6.28)
        k = g.uniform(2.2, 3.4)
        top = []
        for i in range(n + 1):
            t = i / n
            env = math.sin(math.pi * t) ** 0.7
            sw = 0.6 + 0.4 * abs(math.sin(math.pi * k * t + ph))
            top.append((x0 + (x1 - x0) * t, y - h * env * sw))
        bot = [(x0 + (x1 - x0) * i / 8, y + h * 0.22 * math.sin(math.pi * i / 8) ** 1.4) for i in range(8, -1, -1)]
        s.p(smooth_path(top + bot), c["cloud_under"])
        mid = [(x0 + (x1 - x0) * i / (2 * n), y - h * 0.3 + h * 0.08 * math.sin(i * 1.3 + seed)) for i in range(2 * n, -1, -1)]
        s.p(smooth_path(top + mid), c["cloud"])
    # c14: the strips read as thin flat lines floating over the slope (and their mirrors in the lake): now low
    # banks of lobed cloud whose bases sit behind the forest skirt (redrawn over them), so each is grounded
    # c18: the banks' tops were smooth domes (they read as snow mounds/loaves at full size): each bank is now a
    # low plateau with many small uneven billows (cusps mostly kept, as on Kilimanjaro's belt), a lit cap over
    # the cloud_under body, and its foot behind the forest skirt (redrawn below)
    def bank_cloud(cx, cy, w, h, sd):
        g = random.Random(sd + 300)
        x0, x1 = cx - w / 2, cx + w / 2
        bl = []
        x = x0 + g.uniform(0, 8)
        while x < x1:
            r = h * g.uniform(0.12, 0.3) * (1.5 if g.random() < 0.2 else 1.0)
            bl.append((x, r, g.uniform(-0.05, 0.1) * h))
            x += r * g.uniform(1.1, 1.8)
        m = 110
        xs = [x0 + (x1 - x0) * k / m for k in range(m + 1)]
        tilt = g.uniform(-0.1, 0.1)

        def top_at(x):
            t = (x - x0) / (x1 - x0)
            plat = math.sin(math.pi * t) ** 0.6
            base_top = cy - h * 0.6 * plat - tilt * h * (t - 0.5)
            best = base_top
            for lx, r, off in bl:
                u = (x - lx) / (r * 1.2)
                if abs(u) < 1:
                    best = min(best, base_top + off - r * math.sqrt(1 - u * u) * plat)
            return best
        ys = [top_at(x) for x in xs]
        ys = [ys[0]] + [(ys[k - 1] + 4 * ys[k] + ys[k + 1]) / 6 for k in range(1, m)] + [ys[-1]]
        top = [(xs[k], min(ys[k], cy - 1)) for k in range(m + 1)]
        d = path(top + [(x1 + 4, cy + 40), (x0 - 4, cy + 40)])
        s.p(d, c["cloud_under"])
        cid = s.clip(d)
        dx, dy = lt * h * 0.05, -h * 0.04
        ph = g.uniform(0, 6)
        ysm = [sum(ys[max(0, k - 8):k + 9]) / len(ys[max(0, k - 8):k + 9]) for k in range(m + 1)]
        lower = [(xs[k] + dx, ysm[k] + h * (0.42 + 0.08 * math.sin(k / m * 11 + ph) + 0.05 * math.sin(k / m * 29 + ph)))
                 for k in range(m, -1, -4)]
        s.add(f'<g clip-path="url(#{cid})">')
        s.p(path([(x + dx, y + dy) for x, y in top] + lower), c["cloud"])
        s.add("</g>")
    BILLOW = True
    for (cx, w, h, sd) in [(440, 400, 60, 3), (735, 200, 40, 5), (1075, 330, 54, 8), (1320, 170, 38, 12)]:
        if BILLOW:
            with galib.mark(s, f"cloud-bank-{sd}", "clouds"):
                bank_cloud(cx, 646, w, h * 1.75, sd)
            continue
        d_ = cloud_mass(s, cx, 646, w, h, sd, c["cloud"], c["cloud"], light=lt, aspect=1.15,
                        lobes_n=max(4, int(w / 30)))
        # the shaded lower body of the bank, above the trees: a billowed line (lit swells over shade)
        cc_ = s.clip(d_)
        g_ = random.Random(sd + 100)
        ph_ = g_.uniform(0, 6.28)
        wv = []
        for k in range(25):
            t = k / 24
            x = cx - w / 2 - 20 + (w + 40) * t
            wv.append((x, 646 - h * 0.8 + h * 0.14 * abs(math.sin(t * math.pi * (w / 70.0) + ph_)) + t * lt * -h * 0.1))
        s.add(f'<g clip-path="url(#{cc_})">')
        s.p(smooth_path(wv + [(cx + w / 2 + 30, 700), (cx - w / 2 - 30, 700)]), c["cloud_under"])
        s.add("</g>")
    s.add(f'<g transform="translate(0,{WATER}) scale(1,1.13) translate(0,{-WATER})">')
    s.p(path(fl + [(1620, WATER + 10), (-20, WATER + 10)]), c["forest"])
    s.p(path(fl2 + [(1620, WATER + 10), (-20, WATER + 10)]), c["forest2"])
    s.add("</g>")

    # ---- far shore of Kodachi / Funatsu: dark wooded strip, small houses, hotels to the east (left)
    shore = ridge_pts(PEAK["layers"][3]["ridge"], ymap, tol=2.0)
    shore = [(x, min(max(y, WATER - 30 + 0.6 * (y - 657)), WATER - 8)) for x, y in shore]
    s.p(path(shore + [(1600, WATER + 2), (0, WATER + 2)]), c["shore2"])
    s.p(path([(0, WATER - 9)] + [(x, WATER - 9 + 2 * math.sin(x / 9)) for x in range(0, 1601, 16)] + [(1600, WATER + 2), (0, WATER + 2)]),
        c["shore"])
    # Far-shore villages (Kodachi, Funatsu hotels to the east): ~1.5 km away, so a 7 m house is ~9 px tall.
    # Each village is a compact clump grown into the shore: two or three overlapping tiers stepping up the slope,
    # roofs touching, trees between them; a hotel or two at the east end. Never one row of evenly spaced boxes.
    # c18 (lead: 'scattered tiny white boxes with mirrored boxes in the lake'): the villages are now low clusters
    # of shared-colour hip roofs among trees (walls only a thin strip under the eaves), drawn AFTER the mirror so
    # the lake shows only the wooded shore (night: a few short soft window glints). Here, before the mirror, only
    # the wooded knoll each village is grown into.
    VILLAGES = [(170, 200, 17, True), (560, 96, 9, False), (1080, 124, 12, False)]
    for vi, (cxv, span, _, _) in enumerate(VILLAGES):
        kr = random.Random(50 + vi)
        pts = []
        for i in range(25):
            t = i / 24
            x = cxv - span / 2 - 26 + (span + 52) * t
            bell = math.sin(math.pi * t) ** 0.8
            pts.append((x, WATER - 6 - 20 * bell - kr.uniform(0, 4) * bell))
        s.p(smooth_path(pts + [(cxv + span / 2 + 26, WATER + 1), (cxv - span / 2 - 26, WATER + 1)]), c["shore"],
            'fill-opacity="0.55"')
    # a strip of rounded tree crowns along the water in front of the houses
    def tree_strip():
        tr_ = random.Random(6)
        x = -10
        while x < 1620:
            rw = tr_.uniform(8, 16)
            s.p(smooth_path([(x - rw, WATER), (x - rw * 0.8, WATER - rw * 0.6), (x, WATER - rw * 0.9),
                             (x + rw * 0.8, WATER - rw * 0.6), (x + rw, WATER)]), c["shore"])
            x += rw * tr_.uniform(1.6, 3.0)
    tree_strip()

    # ---- lake with the mirrored mountain
    s.rect(0, WATER, W, H - WATER, s.vgrad(c["lake"], WATER, H))
    mirror(s, mark, WATER, c["lake_tint"], c["lake_a"])
    # (c7: the random pale ripple bars were dropped: reviewers read them as stray white lines on the water)

    # ---- the villages themselves (not mirrored; see c18 note above): ~1.5 km away, a 7 m house ~10 px with roof
    glints = []
    for vi, (cxv, span, nh, hotels) in enumerate(VILLAGES):
        vr = random.Random(70 + vi)
        homes = []
        for i in range(nh):
            u = vr.random()
            tier = 0 if u < 0.45 else (1 if u < 0.82 else 2)
            xw = span * (1 - 0.32 * tier)
            homes.append((tier, cxv + vr.uniform(-xw / 2, xw / 2)))
        if hotels:
            homes += [(1, cxv - span * 0.28), (1, cxv + span * 0.05)]
        homes.sort(key=lambda t: -t[0])
        nhot = 0
        for tier, x in homes:
            hotel = hotels and tier == 1 and nhot < 2 and abs(x - (cxv - span * 0.28)) * abs(x - (cxv + span * 0.05)) < 1e-6
            base = WATER - 6 - tier * 6 - vr.uniform(0, 2)
            if hotel:
                nhot += 1
                w, h = vr.uniform(20, 24), vr.uniform(8, 9.5)
            else:
                w, h = vr.uniform(12, 18), vr.uniform(4, 5.5)
            top = base - h
            s.rect(x, top, w, h + 3, c["wall"])
            s.rect(x, top, w, h + 3, c["shore2"], 'fill-opacity="0.22"')  # walls in the village's shade, not white
            sw_ = w * 0.34
            s.rect(x + w - sw_ if c["light"] == "left" else x, top, sw_, h + 3, c["shore"], 'fill-opacity="0.4"')
            if hotel:
                s.p(path([(x - 1.5, top + 1), (x + 3, top - 3.5), (x + w - 3, top - 3.5), (x + w + 1.5, top + 1)]), c["roof"])
            else:
                rh = vr.uniform(3.8, 5.0)
                s.p(path([(x - 2.2, top + 1.2), (x + w * 0.28, top - rh), (x + w * 0.72, top - rh), (x + w + 2.2, top + 1.2)]),
                    c["roof"])
            if c["win"]:
                rows = [top + 3 + 4.5 * r for r in range(int((h - 3) // 4.5))] if hotel else [top + 1.4]
                for wy in rows:
                    for q in range(int((w - 3) // 5)):
                        if vr.random() < (0.6 if hotel else 0.5):
                            wx = x + 2.5 + q * 5
                            s.rect(wx, wy, 2.2, 1.8, c["win"])
                            if vr.random() < 0.5:
                                glints.append(wx)
        # crowns growing up between and in front of the houses (they hide the house feet)
        for _ in range(6 if hotels else 4):
            tx = cxv + vr.uniform(-span / 2, span / 2)
            rw = vr.uniform(6, 10)
            ty = WATER - 6 - vr.uniform(2, 8)
            s.p(smooth_path([(tx - rw, ty + rw), (tx - rw * 0.8, ty), (tx, ty - rw * 0.7), (tx + rw * 0.8, ty),
                             (tx + rw, ty + rw)]), c["shore2"])
    tree_strip()

    rr = random.Random(9)
    mopen(s, "lake-glints", "glints")
    if mode in ("night", "dusk"):
        if mode == "night":
            # c18 (lead: 'a vertical streak of light standing in the lake reads as a stray column'): no tapering
            # body any more (it read as a translucent wedge); only sparse, thin horizontal glints scattered
            # broadly under the moon, fading toward the viewer
            gr = random.Random(91)
            for _ in range(46):
                t = gr.random() ** 1.3
                y = WATER + 10 + 110 * t
                x = 1080 + gr.gauss(0, 26 + 60 * t)  # eve c4: under the moon's new place (was 300)
                ln = (5 + 16 * t) * gr.uniform(0.5, 1.3)
                th = 0.6 + 0.9 * t
                a = 0.42 * (1 - 0.6 * t) * gr.uniform(0.5, 1.0)
                s.p(f"M{x - ln / 2:.1f},{y:.1f} Q{x:.1f},{y - th:.1f} {x + ln / 2:.1f},{y:.1f} Q{x:.1f},{y + th * 0.7:.1f} "
                    f"{x - ln / 2:.1f},{y:.1f} Z", "#e8e6f6", f'fill-opacity="{min(1.0, a * 1.15):.2f}"')  # c18: cool moonlight, not khaki
        # lit windows: at most a short soft glint each, just under the far shore (night only: at dusk they read
        # as grey dashes on the bright water)
        for wx in (glints[:14] if mode == "night" else []):
            s.rect(wx - 1.5, WATER + 3 + rr.uniform(0, 7), rr.uniform(3, 5), 1.2, c["win"], 'fill-opacity="0.35"')
    mclose(s)

    # ---- near bank (Oishi Park): diagonal rising to the right, flat ochre masses
    # A narrow bank (a third of the old slab) so the reflection keeps the lower frame: a pale wet edge, a
    # stone revetment line, reeds at the water and fallen maple leaves under the tree.
    BK = [(-10, 958), (300, 950), (700, 937), (1100, 920), (1400, 906), (1610, 896)]
    s.p(smooth_path(BK, close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["bank"])
    band = [(-10, 985), (400, 978), (800, 962), (1200, 946), (1610, 932)]
    s.p(smooth_path(band, close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["bank2"])
    band2 = [(-10, 1010), (500, 1004), (1000, 990), (1610, 970)]
    s.p(smooth_path(band2, close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["bank3"])
    # wet edge where bank meets water
    s.p(smooth_path([(x, y - 3) for x, y in BK], close=False)
        + " " + " ".join(f"L{x},{y + 1}" for x, y in reversed(BK)) + " Z", c["streak"],
        f'fill-opacity="{0.16 if mode == "night" else 0.55}"')

    def bank_y(x):
        for (xa, ya), (xb, yb) in zip(BK, BK[1:]):
            if xa <= x <= xb:
                return ya + (yb - ya) * (x - xa) / (xb - xa)
        return BK[-1][1]
    # reeds: short dark blades standing in the shallows, in three stands (c3 calm: balance +0.55, foot 0.111 -- half
    # the blades, wider; fewer larger fallen leaves; susuki clumps of fewer, thicker blades)
    rd = random.Random(31)
    for (x0r, x1r) in [(560, 760), (1040, 1180), (20, 90)]:
        for _ in range(int((x1r - x0r) / 11)):
            xr = rd.uniform(x0r, x1r)
            yb_ = bank_y(xr) + 2
            hr_ = rd.uniform(18, 42) * (1 - 0.5 * abs((xr - x0r) / (x1r - x0r) - 0.5))
            lean = rd.uniform(-5, 7)
            s.p(path([(xr - 2.4, yb_), (xr + lean, yb_ - hr_), (xr + 2.4, yb_)]), c["bank3"] if mode != "night" else "#0c0b24")
    # fallen maple leaves on the bank under the tree
    fl_ = random.Random(33)
    for _ in range(12):
        fx = fl_.uniform(1190, 1400)
        fy = fl_.uniform(bank_y(fx) + 10, H)
        r = fl_.uniform(4.5, 7.5)
        s.p(path([(fx, fy - r), (fx + r * 1.4, fy), (fx, fy + r * 0.8), (fx - r * 1.4, fy)]),
            c["leaf"][fl_.randrange(4)])

    # silver grass (susuki) clumps: thin curved blades and plumes
    def susuki(bx, by, n, hgt, seed):
        g = random.Random(seed)
        for _ in range(n):
            a = g.uniform(-0.5, 0.6)
            h = hgt * g.uniform(0.7, 1.1)
            tx, ty = bx + math.sin(a) * h, by - math.cos(a) * h
            cx_, cy_ = bx + math.sin(a) * h * 0.3, by - h * 0.6
            s.add(f'<path d="M{bx + g.uniform(-8, 8):.1f},{by} Q{cx_:.1f},{cy_:.1f} {tx:.1f},{ty:.1f}" stroke="{c["grass"]}" stroke-width="2.2" fill="none" stroke-linecap="round"/>')
            # plume: a drooping teardrop, sized with its clump (c6: sizes by distance, not one clip-art size)
            k = math.sqrt(hgt / 110.0)
            # c18: a slimmer plume hanging outward and down from the tip (the fat teardrops read as petals)
            side = 1 if math.sin(a + 0.6) >= 0 else -1
            s.p(smooth_path([(tx, ty), (tx + side * 6 * k, ty + 3 * k), (tx + side * 9 * k, ty + 17 * k),
                             (tx + side * 2.5 * k, ty + 8 * k)]), c["plume"])
    susuki(110, 1012, 10, 185, 1)     # nearest, at the frame's foot
    susuki(330, 975, 6, 100, 2)
    susuki(900, 958, 4, 58, 3)        # farther along the bank
    susuki(1060, 952, 3, 40, 4)

    # ---- eve c1 (culture at a glance): a vermilion five-storey pagoda among the trees of the left shore village,
    # two wooden rowboats on Kawaguchiko, and a vermilion torii standing in the shallows (bigger than true)
    verm = {"noon": "#c8402a", "night": "#3a2448", "dusk": "#b04a40"}[mode]
    verm2 = {"noon": "#8e2a1e", "night": "#261838", "dusk": "#7a3036"}[mode]
    dark = {"noon": "#3a3030", "night": "#0c0b24", "dusk": "#2a2236"}[mode]
    px0, pyb = 268, 690
    # eve c2 (known fault: pagoda and boats small at app size): pagoda 1.45x, rowboats 1.5x about their feet
    s.add(f'<g transform="translate({px0},{pyb}) scale(1.45) translate({-px0},{-pyb})">')
    for i in range(5):
        w_ = 15 - i * 1.8
        yb = pyb - i * 9
        s.rect(px0 - w_ * 0.42, yb - 6, w_ * 0.84, 6, verm)
        s.p(path([(px0 - w_ - 3, yb - 5), (px0 + w_ + 3, yb - 5), (px0 + w_ * 0.7, yb - 9), (px0 - w_ * 0.7, yb - 9)]), dark)
    s.rect(px0 - 0.8, pyb - 58, 1.6, 14, dark)
    s.add("</g>")
    # eve c2: seat the pagoda in its temple grove: a few crowns and two temple roofs around its foot
    for (dx, dy, r_, col) in [(-30, 2, 11, "shore"), (28, 3, 12, "shore"), (-14, 4, 8, "shore2"), (44, 4, 8, "shore2")]:
        s.circle(px0 + dx, pyb + dy - r_ * 0.6, r_, c[col])
    for (dx, w_) in [(-50, 22), (58, 18)]:
        hx_, hy_ = px0 + dx, pyb + 4
        s.rect(hx_ - w_ / 2, hy_ - 8, w_, 8, c["wall"])
        s.p(path([(hx_ - w_ / 2 - 3, hy_ - 7), (hx_ + w_ / 2 + 3, hy_ - 7), (hx_ + w_ / 2 - 2, hy_ - 13), (hx_ - w_ / 2 + 2, hy_ - 13)]), c["roof"])
    # rowboats (hull, a thwart line, an oarsman), each with a short dim reflection
    for (bx_, by_, bw, flip) in [(905, 800, 44, 1), (1040, 772, 30, -1)]:
        mopen(s, f"rowboat-{bx_}", "boats")
        s.add(f'<g transform="translate({bx_},{by_}) scale(1.5) translate({-bx_},{-by_})">')
        s.p(path([(bx_ - bw / 2, by_ - 5), (bx_ + bw / 2, by_ - 6), (bx_ + bw * 0.4, by_), (bx_ - bw * 0.42, by_)]), dark)
        s.p(path([(bx_ - bw / 2, by_ + 1), (bx_ + bw * 0.4, by_ + 1), (bx_ + bw * 0.45, by_ + 4), (bx_ - bw * 0.45, by_ + 4)]),
            dark, 'fill-opacity="0.25"')
        s.rect(bx_ - 2.5, by_ - 5 - bw * 0.28, 5, bw * 0.28, dark)
        s.circle(bx_, by_ - 7 - bw * 0.3, bw * 0.07, dark)
        s.add(f'<path d="M{bx_},{by_ - 5 - bw * 0.18} L{bx_ + flip * bw * 0.55},{by_ + 2}" stroke="{dark}" stroke-width="1.6"/>')
        s.add("</g>")
        mclose(s)
    # torii in the shallows: two pillars, the tie beam, and the curved kasagi lintel, with a broken reflection
    tx0, tyb, th = 730, 902, 88
    for sgn in (-1, 1):
        s.rect(tx0 + sgn * 30 - 3.5, tyb - th, 7, th, verm)
        s.rect(tx0 + sgn * 30 - 3.5, tyb + 3, 7, th * 0.35, verm, 'fill-opacity="0.35"')
        s.rect(tx0 + sgn * 30 - 3.5, tyb - 8, 7, 8, dark)
    s.rect(tx0 - 38, tyb - th + 16, 76, 6, verm)
    s.p(f"M{tx0 - 50},{tyb - th - 4} Q{tx0},{tyb - th + 3} {tx0 + 50},{tyb - th - 4} L{tx0 + 46},{tyb - th + 4} "
        f"Q{tx0},{tyb - th + 10} {tx0 - 46},{tyb - th + 4} Z", dark)
    s.p(f"M{tx0 - 46},{tyb - th + 4} Q{tx0},{tyb - th + 10} {tx0 + 46},{tyb - th + 4} L{tx0 + 42},{tyb - th + 9} "
        f"Q{tx0},{tyb - th + 15} {tx0 - 42},{tyb - th + 9} Z", verm)
    s.rect(tx0 - 3, tyb - th + 9, 6, 8, verm2)

    # ---- stone lantern (night: lit) on the bank
    lx, ly = 470, 975
    stone = "#2a2850" if mode == "night" else ("#6e5a52" if mode == "dusk" else "#8f8a7a")
    stone2 = "#1c1a3c" if mode == "night" else ("#4f3f40" if mode == "dusk" else "#6c6758")
    if mode == "night":
        # c18: a soft falloff (three stops, smaller) so the glow is light, not a translucent disc with an edge
        with galib.mark(s, "lantern-glow", "lights"):  # c2: stepped crisp rings (no soft glow)
            galib.glow(s, lx, ly - 76, 58, "#ffc56a", 0.34, steps=3)
        # a warm pool of light on the bank under the lantern (flattened radial falloff, no edge)
        s.add(f'<g transform="translate({lx},{ly + 2}) scale(1,0.16) translate({-lx},{-(ly + 2)})">')
        galib.glow(s, lx, ly + 2, 84, "#ffc56a", 0.27, steps=3)
        s.add("</g>")
    s.rect(lx - 26, ly - 6, 52, 10, stone2)
    s.rect(lx - 7, ly - 52, 14, 48, stone)
    s.rect(lx - 22, ly - 60, 44, 9, stone2)
    s.rect(lx - 17, ly - 92, 34, 32, stone)
    s.rect(lx - 9, ly - 85, 18, 18, "#ffcf6a" if mode == "night" else ("#ffcf8a" if mode == "dusk" else stone2))
    s.p(path([(lx - 34, ly - 92), (lx, ly - 116), (lx + 34, ly - 92), (lx + 26, ly - 98), (lx - 26, ly - 98)]), stone2)
    s.circle(lx, ly - 119, 5, stone2)

    # ---- Japanese maple framing the right edge (deciduous, never evergreen here). c4: scaled to 0.46 about a
    # point past the bottom-right corner so it is cut by the frame edge and stays a low corner accent (lead review
    # c3: at 0.62 it still competed with the cone on the wallpaper).
    # c6 (reviewers: frame edges cut trees): the whole small maple (0.36) now stands inside the frame at the bottom
    # right, its crown low over the bank so it never competes with the cone
    s.add(f'<g transform="translate(1330,{H + 10}) scale(0.36) translate(-1640,{-(H + 10)})">')
    L = c["leaf"]
    tr = [(1395, H + 10), (1405, 880), (1385, 700), (1335, 520), (1300, 390)]
    s.p(smooth_path(tr, close=False) + " L1340,385 L1370,520 L1425,700 L1440,880 L1450,{0} Z".format(H + 10), c["trunk"])
    for (x0, y0, x1, y1, w) in [(1320, 440, 1190, 300, 7), (1330, 470, 1480, 300, 8)]:
        s.add(f'<path d="M{x0},{y0} Q{(x0 + x1) / 2},{y1 + 20} {x1},{y1}" stroke="{c["trunk"]}" stroke-width="{w}" fill="none" stroke-linecap="round"/>')
    br = random.Random(21)

    def lobed(cx, cy, rx, ry, lobes, amp, phase):
        pts = []
        n = lobes * 4
        for k in range(n):
            a = 2 * math.pi * k / n + phase
            r = 1 + amp * (0.5 + 0.5 * math.cos(lobes * (a - phase))) - amp * 0.5
            pts.append((cx + rx * r * math.cos(a), cy + ry * r * math.sin(a)))
        return smooth_path(pts)
    masses = [(1440, 150, 230, 125, 7), (1230, 270, 150, 80, 6), (1520, 360, 150, 85, 6), (1560, 20, 170, 110, 6),
              (1350, 395, 120, 62, 5)]
    lxs = -1 if c["light"] == "left" else 1
    for (cx, cy, rx, ry, lb) in masses:
        s.p(lobed(cx, cy + 12, rx, ry, lb, 0.16, 0.3), L[3])
    for (cx, cy, rx, ry, lb) in masses:
        d = lobed(cx, cy, rx * 0.97, ry * 0.92, lb, 0.16, 0.3)
        s.p(d, L[1])
        cc = s.clip(d)
        s.add(f'<g clip-path="url(#{cc})"><path d="{lobed(cx + lxs * rx * 0.28, cy - ry * 0.32, rx * 0.85, ry * 0.7, lb, 0.18, 0.9)}" fill="{L[0]}"/>'
              f'<path d="{lobed(cx + lxs * rx * 0.5, cy - ry * 0.55, rx * 0.45, ry * 0.4, lb - 2, 0.2, 1.4)}" fill="{L[2]}"/></g>')
        if mode == "night":
            # moonlit rim on the mass's upper-left edge. c18: the old pink ovals read as blotches; now a thin
            # crescent (the mass minus a copy shifted away from the moon), cool muted violet, drawn per mass so a
            # nearer mass covers the rim of the one behind it
            d2 = lobed(cx + rx * 0.07, cy + ry * 0.13, rx * 0.97, ry * 0.92, lb, 0.16, 0.3)
            s.add(f'<g clip-path="url(#{cc})"><path d="{d} {d2}" fill-rule="evenodd" fill="#54457e" fill-opacity="0.9"/></g>')
    # a few falling leaves (small flat diamonds) over the water
    for i in range(0):
        fx, fy = br.uniform(1050, 1560), br.uniform(450, 820)
        s.p(path([(fx, fy - 5), (fx + 5, fy), (fx, fy + 5), (fx - 5, fy)]), L[0] if mode != "night" else L[2])
    if mode == "night":
        pass  # c18: the moonlit rim is drawn per mass above
    s.add("</g>")
    return s.text()


if __name__ == "__main__":
    t = render_all(build, "fuji", "dusk", frame=(1.15, 750))  # eve c1: summit to ~56% of the width
    print("mean s", sum(t) / len(t))
