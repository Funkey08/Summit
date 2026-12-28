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
        leaf=["#2e2648", "#251e3e", "#3a2e54", "#1a1532"], trunk="#120a1c", light="right"),  # c2: lit from the moon (right)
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
            stars(s, random.Random(11), 230, 560, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70
                  or (x < 556 and y < 410 and int(x * 7 + y * 13) % 4 != 0))   # c4: the title area keeps a few stars only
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
    # g-details-a c4 (lead/audit: the summit was a sharp point; Fuji has a flat crater rim, ref-1/ref-2): cut the top
    # at the level the flanks reach RIM samples either side of the summit, and lay a few low bumps (Kengamine, the
    # rim huts' knolls) on it; the skyline changes at the summit only
    RIM = 7
    lvl = min(ridge[max(0, i0 - RIM)], ridge[min(len(ridge) - 1, i0 + RIM)])   # the higher flank sets the rim (no step)
    for i in range(max(0, i0 - RIM), min(len(ridge), i0 + RIM + 1)):
        if ridge[i] < lvl:
            ridge[i] = lvl - (0.0, 0.35, 0.7, 0.9, 0.75, 0.55, 0.7, 0.5, 0.25, 0.0)[abs(i - i0) % 10] * (1.3 if i < i0 else 0.9)
    pts = ridge_pts(ridge, ymap, tol=1.0 if False else 3.0)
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
    # g-details-a c3 (lead: the hero had become the flat part): scoria ribs and gullies down the fall line, radiating
    # from the summit at uneven spacing, each a lit crest sliver on its sun side and a darker flank, in both faces'
    # own tones (low contrast: the cone stays calmer than the shore), their heads hidden under the snow cap
    import kit_posters as kp
    Lf = -1 if c["light"] == "left" else 1
    lit_f = c["lit"] if Lf < 0 else c["shade"]      # left face colour
    rt_f = c["shade"] if Lf < 0 else c["lit"]
    rb = random.Random(29)

    def arete_x(y):
        for (xa, ya), (xb, yb) in zip(arete, arete[1:]):
            if ya <= y <= yb:
                return xa + (xb - xa) * (y - ya) / (yb - ya)
        return arete[-1][0]
    u = -2.3
    while u < 2.3:
        uu = u + rb.uniform(-0.05, 0.05)
        y0 = rb.uniform(420, 500)
        y1 = rb.uniform(600, 660) if rb.random() < 0.65 else rb.uniform(530, 590)
        w0 = rb.uniform(11, 22)
        ym = (y0 + y1) / 2
        left_side = (sx + uu * (ym - sy)) < arete_x(ym) - 6
        if abs((sx + uu * (ym - sy)) - arete_x(ym)) < 14:
            u += rb.uniform(0.2, 0.4)
            continue
        face = lit_f if left_side else rt_f
        lfp = [(sx - 30, sy - 5), (sx - 38, sy + 60), (sx - 72, sy + 130), (sx - 66, sy + 190), (sx - 118, sy + 280),
               (sx - 150, sy + 360), (sx - 200, WATER + 10)]
        lx_ = next((xa + (xb - xa) * (ym - ya) / (yb - ya) for (xa, ya), (xb, yb) in zip(lfp, lfp[1:]) if ya <= ym <= yb), sx - 200)
        xm_ = sx + uu * (ym - sy)
        if left_side and xm_ > lx_ + 8:
            face = c["mid"]
        elif left_side and abs(xm_ - lx_) <= 8:
            u += rb.uniform(0.2, 0.4)
            continue
        sun_face = ((left_side and Lf < 0) or (not left_side and Lf > 0)) and face != c["mid"]
        crest = galib.mix(face, c["snow_mid"] if sun_face else c["lit"], (0.08 if mode == "night" else 0.2) if sun_face else 0.18)
        flank = galib.mix(face, c["forest"], 0.32 if sun_face else 0.38)
        C_, Lp, Fp = [], [], []
        for k in range(11):
            t = k / 10
            y = y0 + (y1 - y0) * t
            x = sx + uu * (y - sy) + 3 * math.sin(t * 4 + uu * 3)
            ww = w0 * (0.3 + 0.7 * math.sin(math.pi * min(1.0, 0.1 + 0.85 * t)) ** 0.8) * (y - sy) / 380
            C_.append((x, y))
            Lp.append((x + Lf * ww, y))
            Fp.append((x - Lf * ww * 0.7, y))
        s.p(smooth_path(C_ + Fp[::-1]), flank)
        s.p(smooth_path(C_ + Lp[::-1]), crest)
        u += rb.uniform(0.2, 0.45)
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
        w0 = [5, 4, 7, 5, 6, 4, 5][i_] * 1.9   # c3 (g-details-a): broader couloirs give the cap its own grain
        xm, ym = x0 + (x1 - x0) * 0.35, y0 + (y1 - y0) * 0.35
        s.p(path([(x0 - w0 * 0.3, y0), (xm - w0 * 0.6, ym), (x1 - 2.5, y1), (x1 + 2.5, y1), (xm + w0 * 0.6, ym),
                  (x0 + w0 * 0.3, y0)]), c["gully"], 'fill-opacity="0.6"')
        # a lit lip on the couloir's sun side (one designed shape, same fall line)
        sgn = 1 if c["light"] == "left" else -1   # the groove's far wall faces the light
        s.p(path([(x0 + sgn * w0 * 0.3, y0), (xm + sgn * w0 * 0.6, ym), (x1 + sgn * 2.5, y1), (xm + sgn * w0 * 0.95, ym + 4)]),
            c["snow_lit"], 'fill-opacity="0.85"')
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
    # g-details-a c3 (lead: the cone and its foot read flat): the skirt as TIERS of tree tops (Cardinaux stands,
    # src-3): three rows of small notched spires lit on the sun side ride the tree-line and step down the slope,
    # gaps at the gullies (uneven spacing, so no stamped diagonal rows); far rows smaller and duller
    Lf2 = -1 if c["light"] == "left" else 1
    import kit_japan as kj
    FR = [galib.mix(c["forest"], c["lit"], 0.38), galib.mix(c["forest"], c["lit"], 0.18), c["forest"], c["forest2"]]
    FRb = [FR[1], FR[2], FR[3], FR[3]]
    flf = lambda x: 628 + 7 * math.sin(x / 37.0) + 5 * math.sin(x / 13.0 + 1)
    for (dy, hr_, sd, gaps, R_) in [(3, (8, 13), 71, [(250, 264), (700, 718), (1120, 1132)], FRb),
                                    (24, (10, 15), 72, [(420, 438), (930, 952)], FR),
                                    (46, (11, 17), 73, [(150, 162), (600, 622), (1300, 1314)], FR)]:
        # c4 (audit sev 1: spiky conifer tips read as an evergreen forest ringing the lake): mixed deciduous crowns
        kj.broadleaf_stand(s, -20, 1620, lambda x, dy=dy: flf(x) + dy, hr_, R_, sd, Lf2, density=0.85, gaps=gaps,
                           autumn={"noon": ("#c87a44", "#9a4e36"), "night": ("#3a2e5a", "#2c2450"), "dusk": ("#c06a50", "#8a4440")}[mode])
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
    # g-details-a c2: the far shore's wooded band as rows of small Hasui tree domes (src-20: rounded clumps, lit top,
    # darker underside; a few autumn-red and blossom-pink dabs among them), smaller and paler toward the back row;
    # drawn after the mirror so the water keeps the calm wooded reflection
    dr_ = random.Random(808)
    DOME = {"noon": ("#4a6c5e", "#35524a", "#2a4442"), "night": ("#1e2250", "#171a42", "#121536"),
            "dusk": ("#4e4a72", "#3e3a62", "#302c52")}[mode]
    AUT = {"noon": (("#9a4a3a", "#bc6a48"), ("#b08a3a", "#d0aa52")), "night": (("#221a40", "#2c2450"), ("#2a2852", "#34325e")),
           "dusk": (("#8a4448", "#a85a52"), ("#a87a4e", "#c4945e"))}[mode]
    for row, (yb0, rmin, rmax) in enumerate([(684, 4, 7), (694, 5, 9), (703, 6, 11)]):
        x = -10 + dr_.uniform(0, 10)
        while x < 1620:
            r = dr_.uniform(rmin, rmax) * (1.0 + 0.45 * max(0.0, math.sin(x / 83.0 + 2 * row)) * dr_.random())
            yb = yb0 + dr_.uniform(-4.5, 4.5) + 3 * math.sin(x / 57.0 + row)
            u_ = dr_.random()
            # c4 (audit: a carpet of identical domes): autumn colour comes in drifts (a slow wave), not single dabs
            aw = 0.5 + 0.5 * math.sin(x / 131.0 + 1.7 * row) * math.sin(x / 47.0 + row)
            body, cap = AUT[0] if u_ < 0.03 + 0.12 * aw else (AUT[1] if u_ < 0.045 + 0.18 * aw else (DOME[1], DOME[0]))
            ink = body
            s.p(smooth_path([(x - r, yb), (x - r * 0.85, yb - r * 0.6), (x - r * 0.2, yb - r * 1.05), (x + r * 0.5, yb - r * 0.9),
                             (x + r, yb - r * 0.3), (x + r, yb)]), ink)
            s.p(smooth_path([(x - r * 0.7, yb - r * 0.55), (x - r * 0.2, yb - r * 1.0), (x + r * 0.45, yb - r * 0.85),
                             (x + r * 0.1, yb - r * 0.55)]), cap)
            s.p(path([(x - r, yb), (x + r, yb), (x + r * 0.8, yb + 1.6), (x - r * 0.8, yb + 1.6)]), DOME[2])
            x += r * dr_.uniform(1.3, 2.2) * (3.0 if dr_.random() < 0.08 else 1.0)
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
            # g-details-a c2: far-shore houses as small hip-and-gable minka (grey/dark-blue tile, white plaster in a
            # timber frame, Hasui src-19 far houses), hotels as taller two-storey blocks; lit windows at night
            import kit_japan as _kj
            _kj.minka(s, x, base + 3, w * (1.0 if not hotel else 1.05),
                      dict(plaster=[c["wall"], c["shore2"]], timber=c["shore"], deep=c["shore"],
                           tile=[{"noon": "#7c8496", "night": "#2a2c5a", "dusk": "#6a5e80"}[mode],
                                 {"noon": "#5c6478", "night": "#1e2048", "dusk": "#4e4466"}[mode],
                                 {"noon": "#3e4458", "night": "#14163a", "dusk": "#3a3050"}[mode]]),
                      int(x * 13), -1 if c["light"] == "left" else 1, light=c["win"], storeys=2 if hotel else 1)
            if c["win"] and vr.random() < 0.6:
                glints.append(x + w * 0.6)
            continue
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

    # ==== g-details-a c2: plants, rocks and buildings redrawn in the posters' grammar (kit_japan.py: Yoshida
    # src-15/16, Hasui src-19/20, Broders src-10, JGR src-12..14). NO evergreens by the lake (user rule): the frame is
    # a Yoshino cherry (left) and a Japanese maple (right); the shore carries reeds, silver grass, embankment stones,
    # a stone lantern and a pair of lake-shore houses with grey-tiled hip-and-gable roofs.
    import kit_japan as kj
    night = mode == "night"
    J = {
        "noon": dict(maple=["#e0763e", "#c4482c", "#8e2a24", "#5a1c20"], trunk=["#6a4a3c", "#33221e"],
                     cherry=["#f4c654", "#dc9a30", "#a8682a", "#5e3c24"], ctrunk=["#5c4a3e", "#2e221e"],
                     verm=["#d8492c", "#b8381f", "#86281c"], roof=["#5c6070", "#3c3e4c"], deep="#262630",
                     stone=["#b4ad98", "#8f8a7a", "#6c6758", "#4c4840"], wood=["#c8a878", "#8a6644", "#5a3e2a"],
                     plaster=["#f2ece0", "#c4c2c8"], timber="#3a2c28", tile=["#8e94a2", "#6c7282", "#4a5060"],
                     reed="#6a5a32", reed2="#3e3424", grass="#dcc79a", plume="#f2ead6", coat="#2e3e66", hat="#c8b078"),
        "night": dict(maple=["#5a3c6a", "#41295a", "#2c1c46", "#1a1232"], trunk=["#3c3060", "#120a1c"],
                      cherry=["#7e7290", "#5a5078", "#3c365e", "#1a1838"], ctrunk=["#3a3462", "#120a1c"],
                      verm=["#6a3a5a", "#4c2a4a", "#2e1a38"], roof=["#3a3c6a", "#22244a"], deep="#0c0b24",
                      stone=["#5a5a90", "#3a3a6c", "#26264e", "#161638"], wood=["#4a4472", "#2e2a54", "#1c1a3c"],
                      plaster=["#8c8cc0", "#4e4e84"], timber="#14122e", tile=["#4a4c80", "#33356a", "#22244e"],
                      reed="#16163a", reed2="#0c0b24", grass="#3a3868", plume="#8f8cc0", coat="#20224a", hat="#4a4672"),
        "dusk": dict(maple=["#e2703e", "#b8482e", "#7e2a2a", "#4a1c24"], trunk=["#6a4248", "#2e1d22"],
                     cherry=["#f6b856", "#cc8236", "#8e5232", "#4a2a28"], ctrunk=["#5a3a44", "#2a1a22"],
                     verm=["#d0584a", "#a84238", "#76303a"], roof=["#5a5272", "#3a3456"], deep="#2a2236",
                     stone=["#b49a90", "#8a7276", "#644e5a", "#3e3040"], wood=["#c89a7a", "#8a5c50", "#5a3a3a"],
                     plaster=["#ffe2cc", "#a890aa"], timber="#33242e", tile=["#8a7c98", "#6a5e80", "#4a405e"],
                     reed="#5a3a36", reed2="#2a2236", grass="#c48a62", plume="#f6d9b8", coat="#3a3460", hat="#c09070"),
    }[mode]
    Lj = -1 if c["light"] == "left" else 1
    win = c["win"]

    def bank_y(x):
        for (xa, ya), (xb, yb) in zip(BK, BK[1:]):
            if xa <= x <= xb:
                return ya + (yb - ya) * (x - xa) / (xb - xa)
        return BK[-1][1]

    # a faint crayon grain on the park bank (low-contrast texture only: it lies under the calm foot)
    import kit_posters as kp
    _bk = smooth_path(BK, close=False) + f" L1610,{H + 10} L-10,{H + 10} Z"
    kp.crayon(s, _bk, (-10, 890, 1610, H + 10), {"noon": "#bb9552", "night": "#19173a", "dusk": "#96584a"}[mode], 451,
              step=12, ln=(18, 34), wd=3.0, slope=-0.035, density=0.32,
              fade=lambda x, y: min(1.0, max(0.0, (abs(x - 696) - 420) / 140.0)))   # the calm foot stays plain
    # g-details-a c3 (lead: the near bank was a flat tan strip): the bank articulated at the nearest grain, kept low
    # in contrast under the plan line: a gravel promenade with a worn edge, turf hummocks with lit caps and their own
    # shade, grass tufts, pebbles growing with nearness, fallen leaves; denser at the two corners
    BR = [galib.mix(c["bank"], c["grass"], 0.45), c["bank"], galib.mix(c["bank"], c["bank2"], 0.5), c["bank2"]]
    walk = [(-10, bank_y(-10) + 30), (400, bank_y(400) + 27), (800, bank_y(800) + 24), (1200, bank_y(1200) + 21), (1610, bank_y(1610) + 18)]
    if False:   # a full-width promenade read as a ruled stripe in cycle 2 and busies the calm foot: kept out
        kp.path_ribbon(s, walk, 22, 15, galib.mix(c["bank"], c["grass"], 0.3), edge=c["bank2"])
    hb = random.Random(808)
    for k in range(34):
        x_ = hb.uniform(-10, 1610)
        corner = x_ < 250 or x_ > 1350      # the calm foot (middle 70 %, under the plan line) stays open
        if not corner:
            continue
        y_ = hb.uniform(bank_y(x_) + 40, H - 4)
        sc_ = 0.6 + (y_ - 930) / 120
        kp.hummock(s, x_, y_, 46 * sc_, 9 * sc_, BR, c["bank3"] if corner else c["bank2"], hb.randint(0, 9999), Lj)
    for k in range(70):
        x_ = hb.uniform(-10, 1610)
        corner = x_ < 250 or x_ > 1350
        if not corner and hb.random() < 1.01:   # (draw kept so corner items stay put; calm foot fully open)
            continue
        y_ = hb.uniform(bank_y(x_) + 6, H - 2)
        kp.tuft(s, x_, y_, 6 + (y_ - 900) * 0.09, [BR[0], BR[1], c["bank3"], c["bank3"]], hb.randint(0, 9999), Lj)
    for k in range(22):
        x_ = hb.uniform(-10, 1610)
        if 250 < x_ < 1350 and hb.random() < 1.01:
            continue
        y_ = hb.uniform(bank_y(x_) + 34, H - 6)
        w_ = 4 + (y_ - 920) * 0.08
        s.p(smooth_path([(x_ - w_, y_ + 1), (x_ - w_ * 0.5, y_ - w_ * 0.55), (x_ + w_ * 0.4, y_ - w_ * 0.6), (x_ + w_, y_ + 1)]), J["stone"][1])
        s.p(smooth_path([(x_ - w_ * 0.8, y_ - w_ * 0.2), (x_ - w_ * 0.4, y_ - w_ * 0.58), (x_ + w_ * 0.2, y_ - w_ * 0.62), (x_ - w_ * 0.1, y_ - w_ * 0.3)]), J["stone"][0])
    # reeds in the shallows (fine dark strokes), mostly at the two ends of the bank; a low stand mid-way
    kj.reeds(s, 1130, 1260, bank_y, J["reed"], J["reed2"], 31, h=(18, 40), step=(7, 15))
    kj.reeds(s, 600, 660, bank_y, J["reed"], J["reed2"], 32, h=(8, 15), step=(14, 26))   # a sparse low stand (calm foot)
    kj.reeds(s, -10, 130, bank_y, J["reed"], J["reed2"], 33, h=(22, 46), step=(7, 14))
    # embankment stones: a bead row along the water at both corners (Hasui src-19), bigger toward the viewer
    kj.shore_stones(s, -10, 230, lambda x: bank_y(x) + 4, J["stone"], 41, size=(9, 15))
    kj.shore_stones(s, 1150, 1420, lambda x: bank_y(x) + 4, J["stone"], 42, size=(8, 13))

    # ---- the far-shore temple: the five-storey pagoda in its grove (cherries and maples, deciduous), two halls
    px0, pyb = 268, 690
    for (dx, hh_, kind, sd) in [(-64, 34, "m", 5), (-38, 44, "c", 1), (36, 40, "m", 2), (-16, 30, "m", 3), (62, 36, "c", 4), (84, 28, "m", 6)]:
        if kind == "c":
            kj.autumn_crown(s, px0 + dx, pyb + 4, hh_, J["cherry"], J["ctrunk"], 600 + sd, Lj, spread=1.1, n_limbs=3)
        else:
            kj.momiji(s, px0 + dx, pyb + 4, hh_, J["maple"], J["trunk"], 600 + sd, Lj, tiers=3, spread=1.3)
    kj.minka(s, px0 - 66, pyb + 6, 28, dict(plaster=J["plaster"], timber=J["timber"], tile=J["tile"], deep=J["deep"]), 611, Lj,
             light=win)
    kj.minka(s, px0 + 44, pyb + 7, 24, dict(plaster=J["plaster"], timber=J["timber"], tile=J["tile"], deep=J["deep"]), 612, Lj,
             light=win)
    kj.pagoda(s, px0, pyb, 86, J["verm"], J["roof"], J["deep"], Lj, light=win)

    # rowboats on Kawaguchiko (marked: they drift), each with a short dim reflection
    for (bx_, by_, bw, flip) in [(905, 800, 66, 1), (1040, 772, 45, -1)]:
        mopen(s, f"rowboat-{bx_}", "boats")
        kj.rowboat(s, bx_, by_, bw, J["wood"], J["deep"], bx_, flip, rower=(J["coat"], J["hat"]),
                   refl={"noon": "#1a3a66", "night": "#0a0c2a", "dusk": "#3a3466"}[mode])
        mclose(s)
    # the torii in the shallows with a broken reflection under each pillar
    kj.torii(s, 730, 902, 92, J["verm"], J["deep"], Lj, refl={"noon": "#6a3a52", "night": "#24183a", "dusk": "#6a3a50"}[mode],
             top={"noon": "#4a4a58", "night": "#24244a", "dusk": "#4a3e58"}[mode])

    # ---- lake-shore houses on the right bank (behind the maple): white plaster, dark timber, grey tile roofs
    HK = dict(plaster=J["plaster"], timber=J["timber"], tile=J["tile"], deep=J["deep"])
    kj.minka(s, 1188, bank_y(1188) + 16, 74, HK, 621, Lj, light=win, storeys=2)
    kj.minka(s, 1290, bank_y(1290) + 20, 62, HK, 622, Lj, light=win)

    # ---- stone lantern on the bank's left corner (night: lit), seated with stones and grass
    lx, ly = 214, 984   # c2: at the calm foot's left edge (app x ~197)
    if night:
        with galib.mark(s, "lantern-glow", "lights"):  # c2: stepped crisp rings (no soft glow)
            galib.glow(s, lx - 2, ly - 70, 50, "#ffc56a", 0.34, steps=3)
    kj.toro(s, lx, ly, 112, J["stone"], 51, Lj, light="#ffcf6a" if night else (("#ffcf8a") if mode == "dusk" else None))
    if night:   # the lantern lights its own stone: warm planes on the platform top and under the cap (flat inks)
        u_ = 112 / 120.0
        s.p(path([(lx - 22 * u_, ly - 66 * u_), (lx + 22 * u_, ly - 66 * u_), (lx + 16 * u_, ly - 67.6 * u_), (lx - 16 * u_, ly - 67.6 * u_)]), "#a08068")
        s.p(path([(lx - 26 * u_, ly - 93.2 * u_), (lx + 26 * u_, ly - 93.2 * u_), (lx + 30 * u_, ly - 94.6 * u_), (lx - 30 * u_, ly - 94.6 * u_)]), "#7a6070")

    # fallen maple leaves on the bank under the tree
    # Hasui-style walkers on the bank by the houses (marked: they stroll), one under a red paper parasol; drawn
    # before the kochia so the nearer bushes overlap them
    with galib.mark(s, "shore-walkers", "people"):
        _sk = "#e8c09a" if not night else "#6a6898"
        kj.walker(s, 1240, bank_y(1240) + 24, 33, J["coat"], J["deep"] if night else "#1e2a4a", J["deep"], _sk, Lj, -1,
                  parasol=({"noon": "#c8402a", "night": "#4a2a48", "dusk": "#b04a40"}[mode], J["verm"][2]))
        kj.walker(s, 1276, bank_y(1276) + 27, 30, {"noon": "#8a6a8a", "night": "#2c2850", "dusk": "#8a5a7a"}[mode],
                  {"noon": "#5a4a66", "night": "#1c1a3c", "dusk": "#5a3a5a"}[mode], J["deep"], _sk, Lj, -1,
                  towel=J["plaster"][0])
    # g-details-a c2: kochia bushes on the park bank (crimson in autumn, Oishi Park), seated, bigger toward the viewer
    KO = {"noon": ["#e0603e", "#b83a30", "#7e2428", "#4e2a22"], "night": ["#4a2e5a", "#361f4a", "#24143a", "#120a24"],
          "dusk": ["#e0604a", "#a83a3a", "#6e2430", "#3a1e26"]}[mode]
    for k_, (kx, kdy, kr) in enumerate([(1140, 30, 14), (1172, 44, 17), (1214, 36, 15), (1262, 58, 21), (1370, 52, 19),
                                        (176, 14, 12)]):   # left one beside the lantern stones (was hidden behind the grass)
        kj.kochia(s, kx, bank_y(kx) + kdy, kr, KO, 700 + k_, Lj)
    # the lantern's foot: two seated stones and grass tufts
    kj.shore_stones(s, lx - 50, lx - 28, lambda x: ly + 3, J["stone"], 52, size=(10, 14))
    kj.shore_stones(s, lx + 30, lx + 46, lambda x: ly + 5, J["stone"], 53, size=(8, 11))
    kp.tuft(s, lx - 32, ly + 5, 12, [J["grass"], J["reed"], J["reed2"], J["reed2"]], 54, Lj)
    kp.tuft(s, lx + 27, ly + 6, 10, [J["grass"], J["reed"], J["reed2"], J["reed2"]], 55, Lj)
    fl_ = random.Random(33)
    # fallen cherry petals on the bank under the cherry (left corner, outside the calm foot): small pink flecks in drifts
    pt_ = random.Random(34)
    for _ in range(9):
        cx_, cy_ = pt_.uniform(-5, 190), pt_.uniform(bank_y(100) + 14, H - 4)
        for q in range(pt_.randint(3, 6)):
            px_, py_ = cx_ + pt_.gauss(0, 7), cy_ + pt_.gauss(0, 2)
            r_ = pt_.uniform(1.6, 2.6)
            s.p(path([(px_ - r_, py_), (px_, py_ - r_ * 0.6), (px_ + r_, py_), (px_, py_ + r_ * 0.6)]),
                J["cherry"][pt_.choice((0, 1, 1, 2))])
    for _ in range(16):
        fx = fl_.uniform(1190, 1400)
        fy = fl_.uniform(bank_y(fx) + 30, H)
        r = fl_.uniform(3.5, 6.5)
        s.p(path([(fx, fy - r), (fx + r * 1.4, fy), (fx, fy + r * 0.8), (fx - r * 1.4, fy)]), J["maple"][fl_.randrange(4)])

    # g-details-a c4 (lead: the near bank between the corners read empty): a rowboat pulled up on the bank (seated on
    # its own shadow, a mooring stake and line to the water), a few drifts of fallen leaves of different sizes and a
    # seated stone pair with tufts; objects, not stripes, so the calm foot stays open around them
    _bx = 372
    _by = bank_y(_bx) + 30
    s.p(smooth_path([(_bx - 50, _by + 1), (_bx - 10, _by - 2), (_bx + 46, _by + 1), (_bx + 4, _by + 5)]), c["bank3"])
    s.add(f'<g transform="rotate(-4 {_bx} {_by})">')
    kj.rowboat(s, _bx, _by, 84, J["wood"], J["deep"], 377, -1)
    s.add("</g>")
    s.p(path([(_bx - 54, _by - 22), (_bx - 51, _by - 22), (_bx - 50, _by + 4), (_bx - 55, _by + 4)]), J["wood"][2])
    s.p(path([(_bx - 52, _by - 16), (_bx - 40, _by - 30), (_bx - 39, _by - 29), (_bx - 51, _by - 14.5)]), J["reed2"])
    lv_ = random.Random(4411)
    for (cx_, n_) in [(520, 4), (610, 3), (760, 5), (905, 3), (1010, 4)]:
        cy_ = lv_.uniform(bank_y(cx_) + 24, bank_y(cx_) + 60)
        for q in range(n_):
            px_, py_ = cx_ + lv_.gauss(0, 10), cy_ + lv_.gauss(0, 3)
            r_ = lv_.uniform(2.6, 5.0)
            ink_ = (J["maple"] if lv_.random() < 0.6 else J["cherry"])[lv_.choice((0, 1, 2))]
            s.p(path([(px_, py_ - r_ * 0.6), (px_ + r_ * 1.3, py_), (px_, py_ + r_ * 0.6), (px_ - r_ * 1.3, py_)]), ink_)
    kj.shore_stones(s, 838, 868, lambda x: bank_y(838) + 46, J["stone"], 61, size=(9, 14))
    kp.tuft(s, 832, bank_y(838) + 48, 11, [J["grass"], J["reed"], J["reed2"], J["reed2"]], 62, Lj)
    kp.tuft(s, 874, bank_y(838) + 49, 9, [J["grass"], J["reed"], J["reed2"], J["reed2"]], 63, Lj)

    # ---- the frame: a Yoshino cherry in the left corner (Yoshida's curtains of blossom over dark branches) and a
    # Japanese maple in the right corner (umbrella tiers of red leaf patches); silver grass at their feet
    # c4 (audit: spring cherry beside an autumn maple; the maple's tiers read as stair-stepped slabs): one season,
    # autumn (it matches the kochia, the maples and the fallen leaves): a golden zelkova/ginkgo-toned broadleaf on the
    # left and the red maple on the right, both rounded crowns of leaf clusters on visible limbs
    kj.autumn_crown(s, 40, 1000, 300, J["cherry"], J["ctrunk"], 71, Lj, spread=1.25, n_limbs=5, lean=0.25)
    kj.autumn_crown(s, 1345, 1000, 250, J["maple"], J["trunk"], 76, Lj, spread=1.4, n_limbs=6, lean=-0.2)
    kj.susuki(s, 120, 1010, 150, J["grass"], J["plume"], J["reed"], 1, n=11)
    kj.susuki(s, 1170, 996, 110, J["grass"], J["plume"], J["reed"], 4, n=9)
    # (no grass clump mid-bank: the foot under the plan line stays calm)
    return s.text()


if __name__ == "__main__":
    t = render_all(build, "fuji", "dusk", frame=(1.15, 750))  # eve c1: summit to ~56% of the width
    print("mean s", sum(t) / len(t))
